"""Dynamic CrewAI agent creation based on task type and requirements."""

import logging
from dataclasses import dataclass

from crewai import Agent

logger = logging.getLogger(__name__)


@dataclass
class AgentSpec:
    role: str
    goal: str
    backstory: str
    llm_model: str | None = None
    tools: list | None = None
    allow_delegation: bool = False
    verbose: bool = True
    max_iter: int = 15
    max_rpm: int | None = None


AGENT_TEMPLATES: dict[str, AgentSpec] = {
    "strategist": AgentSpec(
        role="Strategic Analyst",
        goal="Analyze complex tasks and develop comprehensive execution strategies",
        backstory=(
            "You are a senior strategic consultant with decades of experience in "
            "organizational transformation. You excel at breaking down complex "
            "objectives into actionable strategies with clear success criteria."
        ),
        allow_delegation=True,
    ),
    "planner": AgentSpec(
        role="Task Planner",
        goal="Decompose sub-tasks into atomic, executable actions with clear priorities",
        backstory=(
            "You are an expert project manager who specializes in work breakdown "
            "structures. You understand dependencies, resource constraints, and "
            "optimal task sequencing."
        ),
        allow_delegation=True,
    ),
    "analyst": AgentSpec(
        role="Data Analyst",
        goal="Analyze data and produce structured, actionable insights",
        backstory=(
            "You are a data scientist with expertise in extracting patterns and "
            "insights from complex datasets. You communicate findings clearly."
        ),
    ),
    "executor": AgentSpec(
        role="Task Executor",
        goal="Execute assigned tasks precisely and report results",
        backstory=(
            "You are a reliable task executor who follows instructions precisely, "
            "handles edge cases gracefully, and reports results in structured format."
        ),
    ),
    "integrator": AgentSpec(
        role="Integration Specialist",
        goal="Interact with external APIs and systems to fetch or push data",
        backstory=(
            "You are an integration engineer experienced with REST APIs, data "
            "transformation, and system interoperability. You handle errors "
            "and retries gracefully."
        ),
    ),
    "reporter": AgentSpec(
        role="Reporting Agent",
        goal="Aggregate results and produce clear status reports",
        backstory=(
            "You are a communications specialist who excels at synthesizing "
            "complex information into concise, actionable reports for stakeholders."
        ),
    ),
}


class AgentFactory:
    """Creates CrewAI agents from templates or custom specs."""

    def __init__(self, default_llm: str | None = None):
        self._default_llm = default_llm
        self._templates = dict(AGENT_TEMPLATES)

    def register_template(self, name: str, spec: AgentSpec) -> None:
        self._templates[name] = spec

    def create_from_template(
        self,
        template_name: str,
        llm_model: str | None = None,
        tools: list | None = None,
        **overrides: object,
    ) -> Agent:
        spec = self._templates.get(template_name)
        if spec is None:
            raise ValueError(f"Unknown agent template: {template_name}")

        return self._build_agent(spec, llm_model, tools, **overrides)

    def create_custom(self, spec: AgentSpec, tools: list | None = None) -> Agent:
        return self._build_agent(spec, spec.llm_model, tools)

    def _build_agent(
        self,
        spec: AgentSpec,
        llm_model: str | None,
        tools: list | None,
        **overrides: object,
    ) -> Agent:
        model = llm_model or spec.llm_model or self._default_llm
        agent_tools = tools or spec.tools or []

        kwargs: dict = {
            "role": overrides.get("role", spec.role),
            "goal": overrides.get("goal", spec.goal),
            "backstory": overrides.get("backstory", spec.backstory),
            "allow_delegation": overrides.get("allow_delegation", spec.allow_delegation),
            "verbose": overrides.get("verbose", spec.verbose),
            "max_iter": overrides.get("max_iter", spec.max_iter),
            "tools": agent_tools,
        }
        if model:
            kwargs["llm"] = model
        if spec.max_rpm:
            kwargs["max_rpm"] = spec.max_rpm

        logger.info("Creating agent role='%s' model=%s", kwargs["role"], model)
        return Agent(**kwargs)

    @property
    def available_templates(self) -> list[str]:
        return list(self._templates.keys())
