"""Agent Lifecycle Management with pool limits per department."""

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

logger = logging.getLogger(__name__)


class PooledAgentStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    TERMINATED = "terminated"


@dataclass
class PooledAgent:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    role: str = ""
    agent_type: str = "operative"
    status: PooledAgentStatus = PooledAgentStatus.IDLE
    llm_model: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_active: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    tasks_completed: int = 0
    metadata: dict = field(default_factory=dict)


class AgentPool:
    """Manages a bounded pool of agents for a department."""

    def __init__(self, dept_id: str, max_size: int = 5):
        self.dept_id = dept_id
        self.max_size = max_size
        self._agents: dict[str, PooledAgent] = {}

    @property
    def active_count(self) -> int:
        return sum(
            1 for a in self._agents.values()
            if a.status != PooledAgentStatus.TERMINATED
        )

    @property
    def busy_count(self) -> int:
        return sum(
            1 for a in self._agents.values()
            if a.status == PooledAgentStatus.BUSY
        )

    @property
    def idle_count(self) -> int:
        return sum(
            1 for a in self._agents.values()
            if a.status == PooledAgentStatus.IDLE
        )

    def acquire(self, role: str, llm_model: str | None = None) -> PooledAgent | None:
        """Get an idle agent or create a new one if pool has capacity."""
        for agent in self._agents.values():
            if agent.status == PooledAgentStatus.IDLE and agent.role == role:
                agent.status = PooledAgentStatus.BUSY
                agent.last_active = datetime.now(timezone.utc)
                logger.info("Reusing agent %s for role '%s'", agent.id, role)
                return agent

        if self.active_count >= self.max_size:
            logger.warning(
                "Pool for dept %s is full (%d/%d)",
                self.dept_id,
                self.active_count,
                self.max_size,
            )
            return None

        agent = PooledAgent(role=role, llm_model=llm_model)
        self._agents[agent.id] = agent
        agent.status = PooledAgentStatus.BUSY
        logger.info("Created new agent %s for role '%s' in dept %s", agent.id, role, self.dept_id)
        return agent

    def release(self, agent_id: str) -> None:
        agent = self._agents.get(agent_id)
        if agent and agent.status == PooledAgentStatus.BUSY:
            agent.status = PooledAgentStatus.IDLE
            agent.tasks_completed += 1
            agent.last_active = datetime.now(timezone.utc)

    def terminate(self, agent_id: str) -> None:
        agent = self._agents.get(agent_id)
        if agent:
            agent.status = PooledAgentStatus.TERMINATED

    def terminate_all(self) -> None:
        for agent in self._agents.values():
            agent.status = PooledAgentStatus.TERMINATED

    def cleanup_idle(self, max_idle_seconds: int = 300) -> int:
        """Terminate agents that have been idle too long."""
        now = datetime.now(timezone.utc)
        terminated = 0
        for agent in self._agents.values():
            if agent.status == PooledAgentStatus.IDLE:
                idle_time = (now - agent.last_active).total_seconds()
                if idle_time > max_idle_seconds:
                    agent.status = PooledAgentStatus.TERMINATED
                    terminated += 1
        return terminated

    def status_summary(self) -> dict:
        return {
            "dept_id": self.dept_id,
            "max_size": self.max_size,
            "active": self.active_count,
            "busy": self.busy_count,
            "idle": self.idle_count,
            "agents": [
                {
                    "id": a.id,
                    "role": a.role,
                    "status": a.status.value,
                    "tasks_completed": a.tasks_completed,
                }
                for a in self._agents.values()
                if a.status != PooledAgentStatus.TERMINATED
            ],
        }
