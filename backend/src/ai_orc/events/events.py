"""Event definitions for the AI Orc event system."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class EventType(str, Enum):
    # Task lifecycle
    TASK_CREATED = "task.created"
    TASK_ASSIGNED = "task.assigned"
    TASK_STARTED = "task.started"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"
    TASK_CANCELLED = "task.cancelled"

    # Sub-task flow
    SUBTASK_CREATED = "subtask.created"
    SUBTASK_ASSIGNED = "subtask.assigned"

    # Department events
    DEPT_REPORT = "dept.report"
    DEPT_PLAN_CREATED = "dept.plan_created"

    # Organization events
    ORG_STRATEGY_CREATED = "org.strategy_created"
    ORG_STRATEGY_UPDATE = "org.strategy_update"
    ORG_REVIEW_COMPLETED = "org.review_completed"

    # Agent lifecycle
    AGENT_SPAWNED = "agent.spawned"
    AGENT_RELEASED = "agent.released"
    AGENT_TERMINATED = "agent.terminated"
    AGENT_ERROR = "agent.error"

    # System events
    SYSTEM_ERROR = "system.error"
    SYSTEM_HEALTH = "system.health"


class Exchange(str, Enum):
    ORGANIZATION = "org.events"
    DEPARTMENT = "dept.events"
    TASK = "task.events"
    AGENT = "agent.events"
    SYSTEM = "system.events"


EVENT_EXCHANGE_MAP: dict[EventType, Exchange] = {
    EventType.TASK_CREATED: Exchange.TASK,
    EventType.TASK_ASSIGNED: Exchange.TASK,
    EventType.TASK_STARTED: Exchange.TASK,
    EventType.TASK_COMPLETED: Exchange.TASK,
    EventType.TASK_FAILED: Exchange.TASK,
    EventType.TASK_CANCELLED: Exchange.TASK,
    EventType.SUBTASK_CREATED: Exchange.TASK,
    EventType.SUBTASK_ASSIGNED: Exchange.TASK,
    EventType.DEPT_REPORT: Exchange.DEPARTMENT,
    EventType.DEPT_PLAN_CREATED: Exchange.DEPARTMENT,
    EventType.ORG_STRATEGY_CREATED: Exchange.ORGANIZATION,
    EventType.ORG_STRATEGY_UPDATE: Exchange.ORGANIZATION,
    EventType.ORG_REVIEW_COMPLETED: Exchange.ORGANIZATION,
    EventType.AGENT_SPAWNED: Exchange.AGENT,
    EventType.AGENT_RELEASED: Exchange.AGENT,
    EventType.AGENT_TERMINATED: Exchange.AGENT,
    EventType.AGENT_ERROR: Exchange.AGENT,
    EventType.SYSTEM_ERROR: Exchange.SYSTEM,
    EventType.SYSTEM_HEALTH: Exchange.SYSTEM,
}


@dataclass
class Event:
    event_type: EventType
    payload: dict = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    source: str = ""
    org_id: str | None = None
    dept_id: str | None = None
    task_id: str | None = None
    correlation_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp,
            "source": self.source,
            "org_id": self.org_id,
            "dept_id": self.dept_id,
            "task_id": self.task_id,
            "correlation_id": self.correlation_id,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        return cls(
            event_id=data.get("event_id", str(uuid.uuid4())),
            event_type=EventType(data["event_type"]),
            timestamp=data.get("timestamp", datetime.now(timezone.utc).isoformat()),
            source=data.get("source", ""),
            org_id=data.get("org_id"),
            dept_id=data.get("dept_id"),
            task_id=data.get("task_id"),
            correlation_id=data.get("correlation_id"),
            payload=data.get("payload", {}),
        )
