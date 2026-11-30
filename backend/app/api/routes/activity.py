"""Persistent and filterable activity history API."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityEvent
from app.schemas import ActivityPage
from app.services.datetime_utils import as_utc

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("", response_model=ActivityPage)
def list_activity(
    event_type: str | None = Query(default=None, min_length=1, max_length=64),
    device_id: int | None = Query(default=None, gt=0),
    project_id: int | None = Query(default=None, gt=0),
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    if start:
        start = as_utc(start)
    if end:
        end = as_utc(end)
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="Start date must be before end date.")
    statement = select(ActivityEvent)
    if event_type:
        statement = statement.where(ActivityEvent.event_type == event_type)
    if device_id is not None:
        statement = statement.where(ActivityEvent.device_id == device_id)
    if project_id is not None:
        statement = statement.where(ActivityEvent.project_id == project_id)
    if start:
        statement = statement.where(ActivityEvent.created_at >= start)
    if end:
        statement = statement.where(ActivityEvent.created_at <= end)
    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    items = list(db.scalars(statement.order_by(ActivityEvent.created_at.desc(), ActivityEvent.id.desc())
                            .offset(offset).limit(limit)).all())
    return {"items": items, "total": total, "limit": limit, "offset": offset}
