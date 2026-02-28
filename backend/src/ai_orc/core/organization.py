"""Organization Agent - Strategic layer of the hierarchy.

Interprets user tasks, develops execution strategies, defines KPIs,
and coordinates department-level sub-task assignment.
"""

import json
import logging
import uuid
from dataclasses import dataclass, field

from crewai import Agent, Crew, Process, Task

from ai_orc.core.agent_factory import AgentFactory
from ai_orc.core.policy_engine import PolicyEngine
from ai_orc.router.router import LLMRouter

logger = logging.getLogger(__name__)


@dataclass
class StrategyResult:
    """Output of the Organization-level strategy analysis."""

    goal_summary: str
    success_criteria: list[str]
    kpis: list[dict]
    sub_tasks: list[dict]
    risk_assessment: str
    estimated_complexity: str
    raw_output: str = ""
    metadata: dict = field(default_factory=dict)


@dataclass
class SubTaskAssignment:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    target_department: str = ""
    priority: int = 5
    success_criteria: list[str] = field(default_factory=list)
    kpis: list[dict] = field(default_factory=list)
    context: dict = field(default_factory=dict)


class OrganizationAgent:
    """Top-level strategic agent that analyzes goals and produces execution strategies."""

    def __init__(
        self,
        org_id: str,
        org_name: str,
        llm_router: LLMRouter,
        agent_factory: AgentFactory,
        policy_engine: PolicyEngine | None = None,
        strategy_model: str | None = None,
    ):
        self.org_id = org_id
        self.org_name = org_name
        self._router = llm_router
        self._factory = agent_factory
        self._policy_engine = policy_engine or PolicyEngine()
        self._strategy_model = strategy_model

    async def analyze_and_strategize(
        self,
        user_task: str,
        available_departments: list[dict],
        context: dict | None = None,
    ) -> StrategyResult:
        """Analyze a user task and produce a full execution strategy."""
        dept_descriptions = "\n".join(
            f"- {d['name']} ({d['domain']}): {d.get('description', 'N/A')}"
            for d in available_departments
        )

        system_prompt = (
            f"You are the strategic intelligence layer of organization '{self.org_name}'. "
            "Your job is to analyze a user's goal and produce a comprehensive execution strategy.\n\n"
            "You MUST respond with valid JSON in this exact structure:\n"
            "{\n"
            '  "goal_summary": "concise summary of what the user wants to achieve",\n'
            '  "success_criteria": ["criterion 1", "criterion 2"],\n'
            '  "kpis": [{"name": "KPI name", "target": "target value", "metric": "unit"}],\n'
            '  "sub_tasks": [\n'
            "    {\n"
            '      "title": "sub-task title",\n'
            '      "description": "detailed description of what needs to be done",\n'
            '      "target_department": "department name from the list below",\n'
            '      "priority": 1-10,\n'
            '      "success_criteria": ["criterion"]\n'
            "    }\n"
            "  ],\n"
            '  "risk_assessment": "key risks and mitigations",\n'
            '  "estimated_complexity": "low|medium|high|critical"\n'
            "}"
        )

        prompt = (
            f"## User Task\n{user_task}\n\n"
            f"## Available Departments\n{dept_descriptions}\n\n"
        )
        if context:
            prompt += f"## Additional Context\n{json.dumps(context, indent=2)}\n\n"

        prompt += (
            "Analyze this task and produce a strategy. Break it into sub-tasks "
            "assigned to the most appropriate department(s). Ensure each sub-task "
            "has clear success criteria and is actionable."
        )

        response = await self._router.route(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.3,
            max_tokens=4096,
            force_model=self._strategy_model,
            org_id=self.org_id,
        )

        return self._parse_strategy(response.content)

    def _parse_strategy(self, raw: str) -> StrategyResult:
        try:
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                lines = cleaned.split("\n")
                cleaned = "\n".join(lines[1:-1])
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Failed to parse strategy JSON, wrapping raw output")
            return StrategyResult(
                goal_summary="Failed to parse structured strategy",
                success_criteria=[],
                kpis=[],
                sub_tasks=[],
                risk_assessment="Unable to assess",
                estimated_complexity="unknown",
                raw_output=raw,
            )

        return StrategyResult(
            goal_summary=data.get("goal_summary", ""),
            success_criteria=data.get("success_criteria", []),
            kpis=data.get("kpis", []),
            sub_tasks=data.get("sub_tasks", []),
            risk_assessment=data.get("risk_assessment", ""),
            estimated_complexity=data.get("estimated_complexity", "medium"),
            raw_output=raw,
        )

    async def review_results(
        self,
        original_task: str,
        strategy: StrategyResult,
        department_reports: list[dict],
    ) -> dict:
        """Review department reports against the original strategy."""
        system_prompt = (
            f"You are the strategic reviewer for organization '{self.org_name}'. "
            "Evaluate whether the department results satisfy the original strategy. "
            "Respond with JSON: {\"status\": \"success|partial|failed\", "
            "\"summary\": \"...\", \"gaps\": [...], \"next_actions\": [...]}"
        )

        prompt = (
            f"## Original Task\n{original_task}\n\n"
            f"## Strategy\n{json.dumps({'goal': strategy.goal_summary, 'criteria': strategy.success_criteria}, indent=2)}\n\n"
            f"## Department Reports\n{json.dumps(department_reports, indent=2)}\n\n"
            "Evaluate the results against the strategy and identify any gaps."
        )

        response = await self._router.route(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.2,
            max_tokens=2048,
            force_model=self._strategy_model,
            org_id=self.org_id,
        )

        try:
            cleaned = response.content.strip()
            if cleaned.startswith("```"):
                lines = cleaned.split("\n")
                cleaned = "\n".join(lines[1:-1])
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return {"status": "unknown", "summary": response.content, "gaps": [], "next_actions": []}

    def create_sub_task_assignments(
        self,
        strategy: StrategyResult,
    ) -> list[SubTaskAssignment]:
        assignments = []
        for st in strategy.sub_tasks:
            assignments.append(
                SubTaskAssignment(
                    title=st.get("title", "Untitled"),
                    description=st.get("description", ""),
                    target_department=st.get("target_department", ""),
                    priority=st.get("priority", 5),
                    success_criteria=st.get("success_criteria", []),
                )
            )
        return assignments
