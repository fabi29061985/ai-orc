"""Department Agent - Tactical layer of the hierarchy.

Receives sub-tasks from the organization level, decomposes them into
atomic actions, selects models, schedules execution, and aggregates results.
"""

import json
import logging
import uuid
from dataclasses import dataclass, field

from ai_orc.core.agent_factory import AgentFactory
from ai_orc.core.agent_pool import AgentPool
from ai_orc.router.providers.base import ModelTier
from ai_orc.router.router import LLMRouter

logger = logging.getLogger(__name__)


@dataclass
class AtomicAction:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    action_type: str = "execute"
    required_tools: list[str] = field(default_factory=list)
    recommended_model_tier: str = "medium"
    priority: int = 5
    depends_on: list[str] = field(default_factory=list)
    estimated_tokens: int = 0
    context: dict = field(default_factory=dict)


@dataclass
class ExecutionPlan:
    sub_task_id: str
    sub_task_title: str
    actions: list[AtomicAction]
    execution_order: list[list[str]]  # groups of action IDs that can run in parallel
    total_estimated_tokens: int = 0
    estimated_cost_usd: float = 0.0
    raw_output: str = ""


@dataclass
class DepartmentReport:
    dept_id: str
    dept_name: str
    sub_task_id: str
    status: str = "completed"
    results: list[dict] = field(default_factory=list)
    summary: str = ""
    metrics: dict = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


class DepartmentAgent:
    """Tactical agent that manages task decomposition and execution within a domain."""

    def __init__(
        self,
        dept_id: str,
        dept_name: str,
        domain: str,
        llm_router: LLMRouter,
        agent_factory: AgentFactory,
        agent_pool: AgentPool | None = None,
        planner_model: str | None = None,
    ):
        self.dept_id = dept_id
        self.dept_name = dept_name
        self.domain = domain
        self._router = llm_router
        self._factory = agent_factory
        self._pool = agent_pool or AgentPool(dept_id)
        self._planner_model = planner_model

    async def plan_execution(
        self,
        sub_task_id: str,
        sub_task_title: str,
        sub_task_description: str,
        context: dict | None = None,
    ) -> ExecutionPlan:
        """Decompose a sub-task into atomic, executable actions."""
        system_prompt = (
            f"You are the task planner for the '{self.dept_name}' department "
            f"(domain: {self.domain}). Decompose the given sub-task into concrete, "
            "atomic actions that can be executed by specialized agents.\n\n"
            "Respond with valid JSON:\n"
            "{\n"
            '  "actions": [\n'
            "    {\n"
            '      "title": "action title",\n'
            '      "description": "what exactly to do",\n'
            '      "action_type": "execute|analyze|integrate|report",\n'
            '      "required_tools": ["tool_name"],\n'
            '      "recommended_model_tier": "heavy|medium|light",\n'
            '      "priority": 1-10,\n'
            '      "depends_on": [],\n'
            '      "estimated_tokens": 1000\n'
            "    }\n"
            "  ],\n"
            '  "execution_order": [["action_id_1"], ["action_id_2", "action_id_3"]]\n'
            "}\n\n"
            "execution_order contains groups of actions. Actions within a group "
            "can run in parallel; groups run sequentially."
        )

        prompt = (
            f"## Sub-Task: {sub_task_title}\n\n"
            f"{sub_task_description}\n\n"
        )
        if context:
            prompt += f"## Context\n{json.dumps(context, indent=2)}\n"

        response = await self._router.route(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.3,
            max_tokens=4096,
            force_tier=ModelTier.MEDIUM,
            dept_id=self.dept_id,
        )

        return self._parse_plan(sub_task_id, sub_task_title, response.content)

    def _parse_plan(
        self, sub_task_id: str, sub_task_title: str, raw: str
    ) -> ExecutionPlan:
        try:
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                lines = cleaned.split("\n")
                cleaned = "\n".join(lines[1:-1])
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Failed to parse execution plan JSON")
            fallback_action = AtomicAction(
                title=sub_task_title,
                description=f"Execute the full sub-task: {raw[:500]}",
                action_type="execute",
                recommended_model_tier="medium",
            )
            return ExecutionPlan(
                sub_task_id=sub_task_id,
                sub_task_title=sub_task_title,
                actions=[fallback_action],
                execution_order=[[fallback_action.id]],
                raw_output=raw,
            )

        actions = []
        for a in data.get("actions", []):
            action = AtomicAction(
                title=a.get("title", ""),
                description=a.get("description", ""),
                action_type=a.get("action_type", "execute"),
                required_tools=a.get("required_tools", []),
                recommended_model_tier=a.get("recommended_model_tier", "medium"),
                priority=a.get("priority", 5),
                depends_on=a.get("depends_on", []),
                estimated_tokens=a.get("estimated_tokens", 0),
            )
            actions.append(action)

        action_ids = [a.id for a in actions]
        exec_order = data.get("execution_order")
        if not exec_order:
            exec_order = [[aid] for aid in action_ids]

        total_tokens = sum(a.estimated_tokens for a in actions)

        return ExecutionPlan(
            sub_task_id=sub_task_id,
            sub_task_title=sub_task_title,
            actions=actions,
            execution_order=exec_order,
            total_estimated_tokens=total_tokens,
            raw_output=raw,
        )

    async def aggregate_results(
        self,
        sub_task_id: str,
        action_results: list[dict],
    ) -> DepartmentReport:
        """Aggregate individual action results into a department report."""
        system_prompt = (
            f"You are the reporting agent for '{self.dept_name}'. "
            "Synthesize the action results into a concise department report.\n\n"
            "Respond with JSON:\n"
            "{\n"
            '  "status": "completed|partial|failed",\n'
            '  "summary": "concise summary",\n'
            '  "key_findings": ["finding 1", "finding 2"],\n'
            '  "metrics": {"actions_completed": N, "actions_failed": N}\n'
            "}"
        )

        prompt = f"## Action Results\n{json.dumps(action_results, indent=2)}"

        response = await self._router.route(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.2,
            max_tokens=2048,
            force_tier=ModelTier.LIGHT,
            dept_id=self.dept_id,
        )

        try:
            cleaned = response.content.strip()
            if cleaned.startswith("```"):
                lines = cleaned.split("\n")
                cleaned = "\n".join(lines[1:-1])
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            data = {"status": "completed", "summary": response.content}

        return DepartmentReport(
            dept_id=self.dept_id,
            dept_name=self.dept_name,
            sub_task_id=sub_task_id,
            status=data.get("status", "completed"),
            results=action_results,
            summary=data.get("summary", ""),
            metrics=data.get("metrics", {}),
        )

    @property
    def pool_status(self) -> dict:
        return self._pool.status_summary()
