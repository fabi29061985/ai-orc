"""Business logic for Department CRUD and pool management."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_orc.models.department import Department, DeptStatus


class DepartmentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        org_id: uuid.UUID,
        name: str,
        domain: str,
        description: str | None = None,
        config: dict | None = None,
        agent_pool_size: int = 5,
    ) -> Department:
        dept = Department(
            org_id=org_id,
            name=name,
            domain=domain,
            description=description,
            config=config or {},
            agent_pool_size=agent_pool_size,
        )
        self.db.add(dept)
        await self.db.flush()
        return dept

    async def get(self, dept_id: uuid.UUID) -> Department | None:
        return await self.db.get(Department, dept_id)

    async def list_by_org(
        self,
        org_id: uuid.UUID,
        status: DeptStatus | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Department], int]:
        query = select(Department).where(Department.org_id == org_id)
        if status:
            query = query.where(Department.status == status)

        count_q = select(Department.id).where(Department.org_id == org_id)
        if status:
            count_q = count_q.where(Department.status == status)

        result = await self.db.execute(query.offset(offset).limit(limit))
        depts = list(result.scalars().all())

        count_result = await self.db.execute(count_q)
        total = len(count_result.all())

        return depts, total

    async def update(self, dept_id: uuid.UUID, **kwargs) -> Department | None:
        dept = await self.get(dept_id)
        if dept is None:
            return None
        for key, value in kwargs.items():
            if value is not None and hasattr(dept, key):
                setattr(dept, key, value)
        await self.db.flush()
        return dept

    async def delete(self, dept_id: uuid.UUID) -> bool:
        dept = await self.get(dept_id)
        if dept is None:
            return False
        await self.db.delete(dept)
        await self.db.flush()
        return True
