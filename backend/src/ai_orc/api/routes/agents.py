"""Agent status and lifecycle endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_orc.api.dependencies import get_current_user
from ai_orc.api.schemas import AgentResponse, AgentStatusEnum, AgentType
from ai_orc.db import get_db
from ai_orc.models.agent import Agent, AgentStatus as AgentStatusModel
from ai_orc.models.agent import AgentType as AgentTypeModel

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=list[AgentResponse])
async def list_agents(
    dept_id: uuid.UUID | None = None,
    agent_type: AgentType | None = None,
    status: AgentStatusEnum | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    query = select(Agent)
    if dept_id:
        query = query.where(Agent.dept_id == dept_id)
    if agent_type:
        query = query.where(Agent.agent_type == AgentTypeModel(agent_type.value))
    if status:
        query = query.where(Agent.status == AgentStatusModel(status.value))

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    agent = await db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.post("/{agent_id}/terminate", response_model=AgentResponse)
async def terminate_agent(
    agent_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    agent = await db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    agent.status = AgentStatusModel.TERMINATED
    await db.flush()
    return agent
