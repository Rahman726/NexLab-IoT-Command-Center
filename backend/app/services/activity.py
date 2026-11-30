"""Helpers for writing non-sensitive persistent activity events."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import ActivityEvent


def record_activity(
    session: Session,
    event_type: str,
    description: str,
    *,
    device_id: int | None = None,
    project_id: int | None = None,
    severity: str | None = None,
    source: str = "api",
    created_at: datetime | None = None,
) -> ActivityEvent:
    """Add an event to the caller's transaction; credentials/payloads are never accepted."""
    event = ActivityEvent(
        event_type=event_type,
        description=description[:1000],
        device_id=device_id,
        project_id=project_id,
        severity=severity,
        source=source,
        created_at=created_at,
    )
    session.add(event)
    session.flush()
    return event
