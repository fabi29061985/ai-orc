"""Task Executor - Operative layer of the hierarchy.

Creates short-lived CrewAI agents for concrete task execution,
manages tool integration, and handles result reporting.
"""

import json
import logging
from dataclasses import dataclass, field

from crewai import Agent, Crew, Process, Task

from ai_orc.core.agent_factory import AgentFactory
from ai_orc.core.agent_pool import AgentPool
from ai_orc.core.department import AtomicAction
from ai_orc.router.providers.base import ModelTier
from ai_orc.router.router import LLMRouter

logger = logging.getLogger(__name__)

ACTION_TYPE_TO_TEMPLATE = {
    "execute": "executor",
    "analyze": "analyst",
    "integrate": "integrator",
    "report": "reporter",
}

TIER_MAP = {
    "heavy": ModelTier.HEAVY,
    "medium": ModelTier.MEDIUM,
    "light": ModelTier.LIGHT,
}


@dataclass
class ActionResult:
    action_id: str
    action_title: str
    status: str = "completed"
    output: str = ""
    structured_data: dict = field(default_factory=dict)
    tokens_used: int = 0
    cost_usd: float = 0.0
    error: str | None = None


class TaskExecutor:
    """Executes atomic actions using CrewAI agents and the LLM router."""

    def __init__(
        self,
        dept_id: str,
        llm_router: LLMRouter,
        agent_factory: AgentFactory,
        agent_pool: AgentPool,
        available_tools: list | None = None,
    ):
        self.dept_id = dept_id
        self._router = llm_router
        self._factory = agent_factory
        self._pool = agent_pool
        self._tools = available_tools or []

    async def execute_action(
        self,
        action: AtomicAction,
        context: dict | None = None,
    ) -> ActionResult:
        """Execute a single atomic action."""
        tier = TIER_MAP.get(action.recommended_model_tier, ModelTier.MEDIUM)

        template = ACTION_TYPE_TO_TEMPLATE.get(action.action_type, "executor")

        pooled = self._pool.acquire(role=template)
        if pooled is None:
            return ActionResult(
                action_id=action.id,
                action_title=action.title,
                status="failed",
                error="Agent pool exhausted",
            )

        try:
            system_prompt = (
                f"You are executing a specific action: '{action.title}'.\n"
                "Execute it precisely and return results in JSON format:\n"
                "{\n"
                '  "result": "description of what was accomplished",\n'
                '  "data": {<any structured output>},\n'
                '  "status": "success|partial|failed"\n'
                "}"
            )

            prompt = f"## Action: {action.title}\n\n{action.description}\n"
            if action.required_tools:
                prompt += f"\n## Available Tools: {', '.join(action.required_tools)}\n"
            if context:
                prompt += f"\n## Context\n{json.dumps(context, indent=2)}\n"

            response = await self._router.route(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.3,
                max_tokens=action.estimated_tokens or 2048,
                force_tier=tier,
                dept_id=self.dept_id,
            )

            try:
                cleaned = response.content.strip()
                if cleaned.startswith("```"):
                    lines = cleaned.split("\n")
                    cleaned = "\n".join(lines[1:-1])
                structured = json.loads(cleaned)
            except json.JSONDecodeError:
                structured = {"result": response.content, "status": "success"}

            return ActionResult(
                action_id=action.id,
                action_title=action.title,
                status=structured.get("status", "completed"),
                output=response.content,
                structured_data=structured.get("data", {}),
                tokens_used=response.total_tokens,
                cost_usd=response.cost_usd,
            )

        except Exception as exc:
            logger.error("Action '%s' failed: %s", action.title, exc)
            return ActionResult(
                action_id=action.id,
                action_title=action.title,
                status="failed",
                error=str(exc),
            )

        finally:
            self._pool.release(pooled.id)

    async def execute_action_group(
        self,
        actions: list[AtomicAction],
        context: dict | None = None,
    ) -> list[ActionResult]:
        """Execute a group of actions (potentially in parallel in future)."""
        results = []
        for action in actions:
            result = await self.execute_action(action, context)
            results.append(result)
        return results

    async def execute_plan(
        self,
        actions: list[AtomicAction],
        execution_order: list[list[str]],
        context: dict | None = None,
    ) -> list[ActionResult]:
        """Execute actions according to the execution plan order."""
        action_map = {a.id: a for a in actions}
        all_results: list[ActionResult] = []
        accumulated_context = dict(context or {})

        for group_ids in execution_order:
            group_actions = []
            for aid in group_ids:
                if aid in action_map:
                    group_actions.append(action_map[aid])

            if not group_actions:
                continue

            group_results = await self.execute_action_group(group_actions, accumulated_context)
            all_results.extend(group_results)

            for r in group_results:
                if r.structured_data:
                    accumulated_context[r.action_id] = r.structured_data

        return all_results
