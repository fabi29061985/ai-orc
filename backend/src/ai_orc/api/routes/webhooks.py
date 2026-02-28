"""Webhook endpoints for external triggers and status callbacks."""

import logging

from fastapi import APIRouter, Depends, HTTPException

from ai_orc.api.dependencies import get_current_user
from ai_orc.api.schemas import WebhookTrigger
from ai_orc.events.events import Event, EventType

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
logger = logging.getLogger(__name__)


@router.post("/trigger")
async def trigger_event(
    body: WebhookTrigger,
    _user: dict = Depends(get_current_user),
):
    """Accept an external webhook trigger and convert to an internal event."""
    try:
        event_type = EventType(body.event_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid event type: {body.event_type}. "
            f"Valid types: {[e.value for e in EventType]}",
        )

    event = Event(
        event_type=event_type,
        payload=body.payload,
        source="webhook",
        org_id=str(body.org_id) if body.org_id else None,
        dept_id=str(body.dept_id) if body.dept_id else None,
        task_id=str(body.task_id) if body.task_id else None,
    )

    logger.info("Webhook trigger received: %s", event_type.value)

    return {
        "status": "accepted",
        "event_id": event.event_id,
        "event_type": event_type.value,
    }


@router.get("/event-types")
async def list_event_types(_user: dict = Depends(get_current_user)):
    """List all available event types for webhook triggers."""
    return {
        "event_types": [
            {"value": e.value, "name": e.name}
            for e in EventType
        ]
    }
