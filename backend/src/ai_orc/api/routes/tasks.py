"""Task CRUD, execution, and sub-task tree endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ai_orc.api.dependencies import get_current_user, get_llm_router
from ai_orc.api.schemas import (
    TaskCreate,
    TaskExecuteRequest,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)
from ai_orc.core.agent_factory import AgentFactory
from ai_orc.core.agent_pool import AgentPool
from ai_orc.core.department import DepartmentAgent
from ai_orc.core.organization import OrganizationAgent
from ai_orc.core.task_executor import TaskExecutor
from ai_orc.db import get_db
from ai_orc.models.task import TaskStatus as TaskStatusModel
from ai_orc.router.router import LLMRouter
from ai_orc.services.department_service import DepartmentService
from ai_orc.services.organization_service import OrganizationService
from ai_orc.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(
    body: TaskCreate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = TaskService(db)
    task = await svc.create(
        org_id=body.org_id,
        title=body.title,
        description=body.description,
        priority=body.priority,
        dept_id=body.dept_id,
        parent_task_id=body.parent_task_id,
        llm_model=body.llm_model,
        metadata_=body.metadata_,
    )
    return task


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    org_id: uuid.UUID,
    status: TaskStatus | None = None,
    dept_id: uuid.UUID | None = None,
    root_only: bool = False,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = TaskService(db)
    tasks, _ = await svc.list_by_org(
        org_id, status=TaskStatusModel(status.value) if status else None,
        dept_id=dept_id, root_only=root_only, offset=offset, limit=limit,
    )
    return tasks


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = TaskService(db)
    task = await svc.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/{task_id}/subtasks", response_model=list[TaskResponse])
async def get_subtasks(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = TaskService(db)
    task = await svc.get_with_subtasks(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task.sub_tasks  # type: ignore[attr-defined]


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: uuid.UUID,
    body: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = TaskService(db)
    update_data = body.model_dump(exclude_unset=True)
    if "status" in update_data and update_data["status"]:
        update_data["status"] = TaskStatusModel(update_data["status"].value)
    task = await svc.update(task_id, **update_data)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = TaskService(db)
    if not await svc.delete(task_id):
        raise HTTPException(status_code=404, detail="Task not found")


@router.post("/execute")
async def execute_task(
    body: TaskExecuteRequest,
    db: AsyncSession = Depends(get_db),
    llm_router: LLMRouter = Depends(get_llm_router),
    _user: dict = Depends(get_current_user),
):
    """Full end-to-end execution: strategy -> planning -> execution -> report."""
    org_svc = OrganizationService(db)
    org = await org_svc.get(body.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    task_svc = TaskService(db)
    root_task = await task_svc.create(
        org_id=body.org_id,
        title=body.description[:100],
        description=body.description,
        priority=body.priority,
    )

    dept_svc = DepartmentService(db)
    depts, _ = await dept_svc.list_by_org(body.org_id)
    dept_list = [
        {"name": d.name, "domain": d.domain, "description": d.description}
        for d in depts
    ]

    factory = AgentFactory()
    org_agent = OrganizationAgent(
        org_id=str(body.org_id),
        org_name=org.name,
        llm_router=llm_router,
        agent_factory=factory,
    )

    await task_svc.update_status(root_task.id, TaskStatusModel.RUNNING)

    try:
        strategy = await org_agent.analyze_and_strategize(
            user_task=body.description,
            available_departments=dept_list,
        )

        assignments = org_agent.create_sub_task_assignments(strategy)
        dept_map = {d.name.lower(): d for d in depts}
        all_results = []

        for assignment in assignments:
            dept = dept_map.get(assignment.target_department.lower())
            if not dept:
                dept = depts[0] if depts else None
            if not dept:
                continue

            sub_task = await task_svc.create(
                org_id=body.org_id,
                title=assignment.title,
                description=assignment.description,
                priority=assignment.priority,
                dept_id=dept.id,
                parent_task_id=root_task.id,
            )

            dept_agent = DepartmentAgent(
                dept_id=str(dept.id),
                dept_name=dept.name,
                domain=dept.domain,
                llm_router=llm_router,
                agent_factory=factory,
            )

            await task_svc.update_status(sub_task.id, TaskStatusModel.RUNNING)

            plan = await dept_agent.plan_execution(
                sub_task_id=str(sub_task.id),
                sub_task_title=assignment.title,
                sub_task_description=assignment.description,
            )

            pool = AgentPool(str(dept.id), max_size=dept.agent_pool_size)
            executor = TaskExecutor(
                dept_id=str(dept.id),
                llm_router=llm_router,
                agent_factory=factory,
                agent_pool=pool,
            )

            action_results = await executor.execute_plan(
                actions=plan.actions,
                execution_order=plan.execution_order,
            )

            report = await dept_agent.aggregate_results(
                sub_task_id=str(sub_task.id),
                action_results=[r.__dict__ for r in action_results],
            )

            await task_svc.update_status(
                sub_task.id,
                TaskStatusModel.COMPLETED,
                result={"report": report.__dict__},
            )
            all_results.append(report.__dict__)

        review = await org_agent.review_results(
            original_task=body.description,
            strategy=strategy,
            department_reports=all_results,
        )

        await task_svc.update_status(
            root_task.id,
            TaskStatusModel.COMPLETED,
            result={"strategy": strategy.__dict__, "review": review, "reports": all_results},
        )

        return {
            "task_id": str(root_task.id),
            "status": "completed",
            "strategy": {
                "goal_summary": strategy.goal_summary,
                "sub_tasks": strategy.sub_tasks,
            },
            "review": review,
            "department_reports": all_results,
        }

    except Exception as exc:
        await task_svc.update_status(
            root_task.id, TaskStatusModel.FAILED, error=str(exc)
        )
        raise HTTPException(status_code=500, detail=f"Execution failed: {exc}")
