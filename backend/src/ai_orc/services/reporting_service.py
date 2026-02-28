"""Reporting service for aggregating execution data."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_orc.models.execution_log import ExecutionLog
from ai_orc.models.task import Task, TaskStatus


class ReportingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_org_summary(self, org_id: uuid.UUID) -> dict:
        status_counts = {}
        for s in TaskStatus:
            q = select(func.count(Task.id)).where(
                Task.org_id == org_id, Task.status == s
            )
            result = await self.db.execute(q)
            status_counts[s.value] = result.scalar() or 0

        total_q = select(func.count(Task.id)).where(Task.org_id == org_id)
        total_result = await self.db.execute(total_q)
        total = total_result.scalar() or 0

        return {
            "org_id": str(org_id),
            "total_tasks": total,
            "task_status_breakdown": status_counts,
        }

    async def get_dept_summary(self, dept_id: uuid.UUID) -> dict:
        status_counts = {}
        for s in TaskStatus:
            q = select(func.count(Task.id)).where(
                Task.dept_id == dept_id, Task.status == s
            )
            result = await self.db.execute(q)
            status_counts[s.value] = result.scalar() or 0

        return {
            "dept_id": str(dept_id),
            "task_status_breakdown": status_counts,
        }

    async def get_execution_logs(
        self,
        task_id: uuid.UUID | None = None,
        agent_id: uuid.UUID | None = None,
        limit: int = 100,
    ) -> list[ExecutionLog]:
        query = select(ExecutionLog)
        if task_id:
            query = query.where(ExecutionLog.task_id == task_id)
        if agent_id:
            query = query.where(ExecutionLog.agent_id == agent_id)
        query = query.order_by(ExecutionLog.created_at.desc()).limit(limit)

        result = await self.db.execute(query)
        return list(result.scalars().all())
