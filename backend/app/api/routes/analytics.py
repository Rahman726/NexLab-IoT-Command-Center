"""Analytics calculated from stored readings and observed connection events."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityEvent, Device, SensorReading
from app.services.datetime_utils import as_utc

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview")
def analytics_overview(
    start: datetime | None = None,
    end: datetime | None = None,
    device_id: int | None = Query(default=None, gt=0),
    project_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=2000, ge=1, le=10000),
    db: Session = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    end_at = as_utc(end) if end else now
    start_at = as_utc(start) if start else end_at - timedelta(days=30)
    if start_at > end_at:
        raise HTTPException(status_code=422, detail="Start date must be before end date.")

    conditions = [SensorReading.recorded_at >= start_at, SensorReading.recorded_at <= end_at]
    if device_id is not None:
        conditions.append(SensorReading.device_id == device_id)
    if project_id is not None:
        conditions.append(Device.project_id == project_id)
    base = select(SensorReading).join(Device, SensorReading.device_id == Device.id).where(*conditions)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = list(db.scalars(base.order_by(SensorReading.recorded_at.desc(), SensorReading.id.desc()).limit(limit)).all())
    rows.reverse()

    grouped: dict[str, list] = {}
    for row in rows:
        grouped.setdefault(row.sensor_type, []).append({
            "timestamp": as_utc(row.recorded_at).isoformat(), "value": row.value, "unit": row.unit,
            "device_id": row.device_id, "source": row.source,
        })
    aggregates = db.execute(select(
        SensorReading.sensor_type, func.count(SensorReading.id), func.min(SensorReading.value),
        func.max(SensorReading.value), func.avg(SensorReading.value),
    ).join(Device, SensorReading.device_id == Device.id).where(*conditions).group_by(SensorReading.sensor_type)).all()
    metrics: dict[str, dict] = {}
    for name, count, minimum, maximum, average in aggregates:
        last_row = db.scalar(select(SensorReading).join(Device, SensorReading.device_id == Device.id)
                             .where(*conditions, SensorReading.sensor_type == name)
                             .order_by(SensorReading.recorded_at.desc(), SensorReading.id.desc()).limit(1))
        metrics[name] = {
            "count": count, "min": minimum, "max": maximum, "average": average,
            "unit": last_row.unit if last_row else None,
            "latest": {"value": last_row.value, "unit": last_row.unit,
                           "timestamp": as_utc(last_row.recorded_at).isoformat(), "source": last_row.source} if last_row else None,
        }
    volume_rows = db.execute(select(func.date(SensorReading.recorded_at), func.count(SensorReading.id))
                             .join(Device, SensorReading.device_id == Device.id).where(*conditions)
                             .group_by(func.date(SensorReading.recorded_at)).order_by(func.date(SensorReading.recorded_at))).all()
    volume = [{"date": day, "count": count} for day, count in volume_rows]

    device_query = select(Device.id, Device.status).where(Device.archived_at.is_(None))
    if project_id is not None:
        device_query = device_query.where(Device.project_id == project_id)
    if device_id is not None:
        device_query = device_query.where(Device.id == device_id)
    status_counts = {"online": 0, "offline": 0, "unknown": 0, "other": 0}
    device_ids = []
    for observed_id, device_status in db.execute(device_query):
        device_ids.append(observed_id)
        status_counts[device_status if device_status in {"online", "offline", "unknown"} else "other"] += 1

    event_conditions = [
        ActivityEvent.created_at <= end_at,
        ActivityEvent.event_type.in_(["device.connected", "device.disconnected"]),
    ]
    if device_id is not None:
        event_conditions.append(ActivityEvent.device_id == device_id)
    if project_id is not None:
        event_conditions.append(ActivityEvent.project_id == project_id)
    connection_events = list(db.scalars(select(ActivityEvent).where(*event_conditions).order_by(
        ActivityEvent.created_at.asc(), ActivityEvent.id.asc())).all())
    transitions: dict[int, list[tuple[datetime, bool]]] = {}
    for event in connection_events:
        if event.device_id is not None:
            transitions.setdefault(event.device_id, []).append(
                (as_utc(event.created_at), event.event_type == "device.connected"))
    uptime = []
    for observed_device, events in transitions.items():
        before = [item for item in events if item[0] <= start_at]
        after = [item for item in events if item[0] > start_at]
        baseline = before[-1] if before else (after[0] if after else None)
        if baseline is None or baseline[0] >= end_at:
            uptime.append({"device_id": observed_device, "available": False, "percent": None,
                           "seconds_online": None, "seconds_observed": 0, "coverage_from": None})
            continue
        coverage_from = max(start_at, baseline[0])
        selected = [baseline] + [item for item in after if item[0] > coverage_from]
        current_online = selected[0][1]
        cursor = coverage_from
        observed_seconds = max(0, int((end_at - coverage_from).total_seconds()))
        online_seconds = 0
        for changed_at, online in selected[1:]:
            bounded = min(changed_at, end_at)
            if current_online:
                online_seconds += max(0, int((bounded - cursor).total_seconds()))
            cursor = bounded
            current_online = online
        if current_online:
            online_seconds += max(0, int((end_at - cursor).total_seconds()))
        uptime.append({"device_id": observed_device, "available": observed_seconds > 0,
                       "percent": round(online_seconds * 100 / observed_seconds, 2) if observed_seconds else None,
                       "seconds_online": online_seconds, "seconds_observed": observed_seconds,
                       "coverage_from": as_utc(coverage_from).isoformat()})
    for observed_device in device_ids:
        if observed_device not in transitions:
            uptime.append({"device_id": observed_device, "available": False, "percent": None,
                           "seconds_online": None, "seconds_observed": 0, "coverage_from": None})
    uptime.sort(key=lambda item: item["device_id"])

    communication_conditions = [ActivityEvent.event_type == "telemetry.received",
                                ActivityEvent.created_at >= start_at, ActivityEvent.created_at <= end_at]
    if device_id is not None:
        communication_conditions.append(ActivityEvent.device_id == device_id)
    if project_id is not None:
        communication_conditions.append(ActivityEvent.project_id == project_id)
    communication_rows = db.execute(select(func.date(ActivityEvent.created_at), func.count(ActivityEvent.id))
                                    .where(*communication_conditions)
                                    .group_by(func.date(ActivityEvent.created_at)).order_by(func.date(ActivityEvent.created_at))).all()

    return {
        "filters": {"start": start_at.isoformat(), "end": end_at.isoformat(), "device_id": device_id, "project_id": project_id},
        "summary": {"total_readings": total, "returned_readings": len(rows), "truncated": total > len(rows),
                    "sensors": metrics, "device_status": status_counts},
        "series": grouped,
        "telemetry_volume": volume,
        "communication_activity": [{"date": day, "count": count} for day, count in communication_rows],
        "uptime": uptime,
        "uptime_notice": "Uptime is calculated only from recorded connection transitions; devices without history are unavailable.",
    }
