"""Alert listing endpoint."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alert
from app.schemas import AlertRead, AlertStatusUpdate

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertRead])
def list_alerts(
    device_id: int | None = Query(default=None, gt=0),
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(open|acknowledged|resolved)$",
    ),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[Alert]:
    statement = select(Alert).order_by(Alert.created_at.desc()).limit(limit)
    if device_id is not None:
        statement = statement.where(Alert.device_id == device_id)
    if status_filter is not None:
        statement = statement.where(Alert.status == status_filter)
    return list(db.scalars(statement).all())


@router.patch("/{alert_id}", response_model=AlertRead)
def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    db: Session = Depends(get_db),
) -> Alert:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.status = payload.status
    db.commit()
    db.refresh(alert)
    return alert
