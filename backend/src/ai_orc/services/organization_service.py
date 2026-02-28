"""Business logic for Organization CRUD and strategy operations."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_orc.models.organization import OrgStatus, Organization


class OrganizationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        name: str,
        description: str | None = None,
        policies: dict | None = None,
        config: dict | None = None,
    ) -> Organization:
        org = Organization(
            name=name,
            description=description,
            policies=policies or {},
            config=config or {},
        )
        self.db.add(org)
        await self.db.flush()
        return org

    async def get(self, org_id: uuid.UUID) -> Organization | None:
        return await self.db.get(Organization, org_id)

    async def list_all(
        self, status: OrgStatus | None = None, offset: int = 0, limit: int = 50
    ) -> tuple[list[Organization], int]:
        query = select(Organization)
        if status:
            query = query.where(Organization.status == status)

        count_q = select(Organization.id)
        if status:
            count_q = count_q.where(Organization.status == status)

        result = await self.db.execute(query.offset(offset).limit(limit))
        orgs = list(result.scalars().all())

        count_result = await self.db.execute(count_q)
        total = len(count_result.all())

        return orgs, total

    async def update(self, org_id: uuid.UUID, **kwargs) -> Organization | None:
        org = await self.get(org_id)
        if org is None:
            return None
        for key, value in kwargs.items():
            if value is not None and hasattr(org, key):
                setattr(org, key, value)
        await self.db.flush()
        return org

    async def delete(self, org_id: uuid.UUID) -> bool:
        org = await self.get(org_id)
        if org is None:
            return False
        await self.db.delete(org)
        await self.db.flush()
        return True
