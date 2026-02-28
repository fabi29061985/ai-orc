"""Department CRUD and pool management endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ai_orc.api.dependencies import get_current_user
from ai_orc.api.schemas import DepartmentCreate, DepartmentResponse, DepartmentUpdate, DeptStatus
from ai_orc.db import get_db
from ai_orc.services.department_service import DepartmentService
from ai_orc.services.reporting_service import ReportingService

router = APIRouter(prefix="/departments", tags=["departments"])


@router.post("", response_model=DepartmentResponse, status_code=201)
async def create_department(
    body: DepartmentCreate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = DepartmentService(db)
    dept = await svc.create(
        org_id=body.org_id,
        name=body.name,
        domain=body.domain,
        description=body.description,
        config=body.config,
        agent_pool_size=body.agent_pool_size,
    )
    return dept


@router.get("", response_model=list[DepartmentResponse])
async def list_departments(
    org_id: uuid.UUID,
    status: DeptStatus | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = DepartmentService(db)
    depts, _ = await svc.list_by_org(org_id, status=status, offset=offset, limit=limit)
    return depts


@router.get("/{dept_id}", response_model=DepartmentResponse)
async def get_department(
    dept_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = DepartmentService(db)
    dept = await svc.get(dept_id)
    if dept is None:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept


@router.patch("/{dept_id}", response_model=DepartmentResponse)
async def update_department(
    dept_id: uuid.UUID,
    body: DepartmentUpdate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = DepartmentService(db)
    dept = await svc.update(dept_id, **body.model_dump(exclude_unset=True))
    if dept is None:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept


@router.delete("/{dept_id}", status_code=204)
async def delete_department(
    dept_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = DepartmentService(db)
    if not await svc.delete(dept_id):
        raise HTTPException(status_code=404, detail="Department not found")


@router.get("/{dept_id}/report")
async def get_dept_report(
    dept_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    svc = DepartmentService(db)
    dept = await svc.get(dept_id)
    if dept is None:
        raise HTTPException(status_code=404, detail="Department not found")

    reporting = ReportingService(db)
    return await reporting.get_dept_summary(dept_id)
