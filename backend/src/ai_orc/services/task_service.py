"""Business logic for Task CRUD and orchestration."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai_orc.models.task import Task, TaskStatus


class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        org_id: uuid.UUID,
        title: str,
        description: str,
        priority: int = 5,
        dept_id: uuid.UUID | None = None,
        parent_task_id: uuid.UUID | None = None,
        llm_model: str | None = None,
        metadata_: dict | None = None,
    ) -> Task:
        task = Task(
            org_id=org_id,
            title=title,
            description=description,
            priority=priority,
            dept_id=dept_id,
            parent_task_id=parent_task_id,
            llm_model=llm_model,
            metadata_=metadata_ or {},
        )
        self.db.add(task)
        await self.db.flush()
        return task

    async def get(self, task_id: uuid.UUID) -> Task | None:
        return await self.db.get(Task, task_id)

    async def get_with_subtasks(self, task_id: uuid.UUID) -> Task | None:
        query = (
            select(Task)
            .where(Task.id == task_id)
            .options(selectinload(Task.sub_tasks))  # type: ignore[attr-defined]
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_by_org(
        self,
        org_id: uuid.UUID,
        status: TaskStatus | None = None,
        dept_id: uuid.UUID | None = None,
        root_only: bool = False,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Task], int]:
        query = select(Task).where(Task.org_id == org_id)
        if status:
            query = query.where(Task.status == status)
        if dept_id:
            query = query.where(Task.dept_id == dept_id)
        if root_only:
            query = query.where(Task.parent_task_id.is_(None))

        query = query.order_by(Task.priority, Task.created_at.desc())

        count_q = select(Task.id).where(Task.org_id == org_id)
        if status:
            count_q = count_q.where(Task.status == status)
        if root_only:
            count_q = count_q.where(Task.parent_task_id.is_(None))

        result = await self.db.execute(query.offset(offset).limit(limit))
        tasks = list(result.scalars().all())

        count_result = await self.db.execute(count_q)
        total = len(count_result.all())

        return tasks, total

    async def update_status(
        self,
        task_id: uuid.UUID,
        status: TaskStatus,
        result: dict | None = None,
        error: str | None = None,
    ) -> Task | None:
        task = await self.get(task_id)
        if task is None:
            return None

        task.status = status
        if status == TaskStatus.RUNNING and task.started_at is None:
            task.started_at = datetime.now(timezone.utc)
        if status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
            task.completed_at = datetime.now(timezone.utc)
        if result is not None:
            task.result = result
        if error is not None:
            task.error = error

        await self.db.flush()
        return task

    async def update(self, task_id: uuid.UUID, **kwargs) -> Task | None:
        task = await self.get(task_id)
        if task is None:
            return None
        for key, value in kwargs.items():
            if value is not None and hasattr(task, key):
                setattr(task, key, value)
        await self.db.flush()
        return task

    async def delete(self, task_id: uuid.UUID) -> bool:
        task = await self.get(task_id)
        if task is None:
            return False
        await self.db.delete(task)
        await self.db.flush()
        return True
