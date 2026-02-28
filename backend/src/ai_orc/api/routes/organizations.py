"""Organization CRUD and strategy endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ai_orc.api.dependencies import get_current_user, get_llm_router
from ai_orc.api.schemas import (
    OrganizationCreate,
    OrganizationResponse,
    OrganizationUpdate,
    OrgStatus,
)
from ai_orc.core.agent_factory import AgentFactory
from ai_orc.core.organization import OrganizationAgent
from ai_orc.db import get_db
from ai_orc.router.router import LLMRouter
from ai_orc.services.department_service import DepartmentService
from ai_orc.services.organization_service import OrganizationService
from ai_orc.services.reporting_service import ReportingService

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationResponse, status_code=201)
async def create_organization(
    body: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = OrganizationService(db)
    org = await svc.create(
        name=body.name,
        description=body.description,
        policies=body.policies,
        config=body.config,
    )
    return org


@router.get("", response_model=list[OrganizationResponse])
async def list_organizations(
    status: OrgStatus | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = OrganizationService(db)
    orgs, _ = await svc.list_all(status=status, offset=offset, limit=limit)
    return orgs


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = OrganizationService(db)
    org = await svc.get(org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


@router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: uuid.UUID,
    body: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = OrganizationService(db)
    org = await svc.update(org_id, **body.model_dump(exclude_unset=True))
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


@router.delete("/{org_id}", status_code=204)
async def delete_organization(
    org_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = OrganizationService(db)
    if not await svc.delete(org_id):
        raise HTTPException(status_code=404, detail="Organization not found")


@router.get("/{org_id}/report")
async def get_org_report(
    org_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = OrganizationService(db)
    org = await svc.get(org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    reporting = ReportingService(db)
    return await reporting.get_org_summary(org_id)


@router.post("/{org_id}/strategize")
async def create_strategy(
    org_id: uuid.UUID,
    body: dict,
    db: AsyncSession = Depends(get_db),
    llm_router: LLMRouter = Depends(get_llm_router),
    _user: dict = Depends(get_current_user),
):
    """Have the organization agent analyze a task and produce a strategy."""
    svc = OrganizationService(db)
    org = await svc.get(org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    dept_svc = DepartmentService(db)
    depts, _ = await dept_svc.list_by_org(org_id)
    dept_list = [
        {"name": d.name, "domain": d.domain, "description": d.description}
        for d in depts
    ]

    agent = OrganizationAgent(
        org_id=str(org_id),
        org_name=org.name,
        llm_router=llm_router,
        agent_factory=AgentFactory(),
    )

    user_task = body.get("task", "")
    if not user_task:
        raise HTTPException(status_code=400, detail="'task' field is required")

    strategy = await agent.analyze_and_strategize(
        user_task=user_task,
        available_departments=dept_list,
        context=body.get("context"),
    )

    await svc.update(org_id, strategy=strategy.__dict__)

    return {
        "goal_summary": strategy.goal_summary,
        "success_criteria": strategy.success_criteria,
        "kpis": strategy.kpis,
        "sub_tasks": strategy.sub_tasks,
        "risk_assessment": strategy.risk_assessment,
        "estimated_complexity": strategy.estimated_complexity,
    }
