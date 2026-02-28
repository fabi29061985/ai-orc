"""Tool registry for managing external system connectors."""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ToolDefinition:
    name: str
    description: str
    handler: Callable
    parameters: dict = field(default_factory=dict)
    requires_auth: bool = False
    category: str = "general"


class ToolRegistry:
    """Central registry for tools available to task agents."""

    def __init__(self):
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.name] = tool
        logger.info("Registered tool: %s (%s)", tool.name, tool.category)

    def unregister(self, name: str) -> bool:
        if name in self._tools:
            del self._tools[name]
            return True
        return False

    def get(self, name: str) -> ToolDefinition | None:
        return self._tools.get(name)

    def list_tools(self, category: str | None = None) -> list[ToolDefinition]:
        tools = list(self._tools.values())
        if category:
            tools = [t for t in tools if t.category == category]
        return tools

    def list_categories(self) -> list[str]:
        return list({t.category for t in self._tools.values()})

    async def execute(self, name: str, **kwargs) -> dict:
        tool = self.get(name)
        if tool is None:
            raise ValueError(f"Tool not found: {name}")

        try:
            result = tool.handler(**kwargs)
            if hasattr(result, "__await__"):
                result = await result
            return {"status": "success", "result": result}
        except Exception as exc:
            logger.error("Tool '%s' execution failed: %s", name, exc)
            return {"status": "error", "error": str(exc)}
