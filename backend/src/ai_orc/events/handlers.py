"""Event handlers that process events and trigger follow-up actions."""

import logging

from ai_orc.events.events import Event, EventType

logger = logging.getLogger(__name__)


async def handle_task_created(event: Event) -> None:
    logger.info(
        "Task created: %s (org=%s, task=%s)",
        event.payload.get("title", "unknown"),
        event.org_id,
        event.task_id,
    )


async def handle_task_assigned(event: Event) -> None:
    logger.info(
        "Task assigned to dept %s: %s",
        event.dept_id,
        event.payload.get("title", "unknown"),
    )


async def handle_task_started(event: Event) -> None:
    logger.info("Task started: %s", event.task_id)


async def handle_task_completed(event: Event) -> None:
    logger.info(
        "Task completed: %s (result_status=%s)",
        event.task_id,
        event.payload.get("status", "unknown"),
    )


async def handle_task_failed(event: Event) -> None:
    logger.error(
        "Task failed: %s (error=%s)",
        event.task_id,
        event.payload.get("error", "unknown"),
    )


async def handle_dept_report(event: Event) -> None:
    logger.info(
        "Department report from %s: %s",
        event.dept_id,
        event.payload.get("summary", "")[:100],
    )


async def handle_strategy_created(event: Event) -> None:
    logger.info(
        "Strategy created for org %s: %s sub-tasks",
        event.org_id,
        len(event.payload.get("sub_tasks", [])),
    )


async def handle_agent_spawned(event: Event) -> None:
    logger.info(
        "Agent spawned in dept %s: role=%s",
        event.dept_id,
        event.payload.get("role", "unknown"),
    )


async def handle_agent_error(event: Event) -> None:
    logger.error(
        "Agent error in dept %s: %s",
        event.dept_id,
        event.payload.get("error", "unknown"),
    )


DEFAULT_HANDLER_MAP: dict[EventType, list] = {
    EventType.TASK_CREATED: [handle_task_created],
    EventType.TASK_ASSIGNED: [handle_task_assigned],
    EventType.TASK_STARTED: [handle_task_started],
    EventType.TASK_COMPLETED: [handle_task_completed],
    EventType.TASK_FAILED: [handle_task_failed],
    EventType.DEPT_REPORT: [handle_dept_report],
    EventType.ORG_STRATEGY_CREATED: [handle_strategy_created],
    EventType.AGENT_SPAWNED: [handle_agent_spawned],
    EventType.AGENT_ERROR: [handle_agent_error],
}


def register_default_handlers(bus: "EventBus") -> None:  # noqa: F821
    """Register all default event handlers on the bus."""
    from ai_orc.events.bus import EventBus

    for event_type, handlers in DEFAULT_HANDLER_MAP.items():
        for handler in handlers:
            bus.subscribe(event_type, handler)
