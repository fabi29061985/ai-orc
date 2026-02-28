"""Pydantic request/response schemas for the REST API."""

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


# --- Organization ---

class OrgStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    policies: dict | None = None
    config: dict | None = None


class OrganizationUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    strategy: dict | None = None
    policies: dict | None = None
    config: dict | None = None
    status: OrgStatus | None = None


class OrganizationResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    strategy: dict | None
    policies: dict | None
    status: OrgStatus
    config: dict | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Department ---

class DeptStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class DepartmentCreate(BaseModel):
    org_id: uuid.UUID
    name: str = Field(..., min_length=1, max_length=255)
    domain: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    config: dict | None = None
    agent_pool_size: int = Field(default=5, ge=1, le=100)


class DepartmentUpdate(BaseModel):
    name: str | None = None
    domain: str | None = None
    description: str | None = None
    config: dict | None = None
    agent_pool_size: int | None = None
    status: DeptStatus | None = None


class DepartmentResponse(BaseModel):
    id: uuid.UUID
    org_id: uuid.UUID
    name: str
    domain: str
    description: str | None
    config: dict | None
    agent_pool_size: int
    status: DeptStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Task ---

class TaskStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskCreate(BaseModel):
    org_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=500)
    description: str
    priority: int = Field(default=5, ge=1, le=10)
    dept_id: uuid.UUID | None = None
    parent_task_id: uuid.UUID | None = None
    llm_model: str | None = None
    metadata_: dict | None = Field(default=None, alias="metadata")


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    priority: int | None = None
    status: TaskStatus | None = None
    dept_id: uuid.UUID | None = None
    llm_model: str | None = None
    result: dict | None = None
    error: str | None = None


class TaskResponse(BaseModel):
    id: uuid.UUID
    org_id: uuid.UUID
    dept_id: uuid.UUID | None
    parent_task_id: uuid.UUID | None
    title: str
    description: str
    priority: int
    status: TaskStatus
    result: dict | None
    error: str | None
    llm_model: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskExecuteRequest(BaseModel):
    """Natural-language task submission."""
    org_id: uuid.UUID
    description: str = Field(..., min_length=1)
    priority: int = Field(default=5, ge=1, le=10)
    force_model: str | None = None


# --- Agent ---

class AgentType(str, Enum):
    STRATEGIC = "strategic"
    TACTICAL = "tactical"
    OPERATIVE = "operative"


class AgentStatusEnum(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    TERMINATED = "terminated"


class AgentResponse(BaseModel):
    id: uuid.UUID
    dept_id: uuid.UUID | None
    role: str
    agent_type: AgentType
    status: AgentStatusEnum
    llm_model: str | None
    config: dict | None
    capabilities: dict | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Webhook ---

class WebhookTrigger(BaseModel):
    event_type: str
    payload: dict = Field(default_factory=dict)
    org_id: uuid.UUID | None = None
    dept_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None


# --- Auth ---

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Generic ---

class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    pages: int


class HealthResponse(BaseModel):
    status: str
    version: str
    providers: dict[str, bool] | None = None


class CostSummaryResponse(BaseModel):
    total_cost_usd: float
    total_tokens: int
    request_count: int
