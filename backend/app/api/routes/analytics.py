"""Analytics calculated from stored readings and observed connection events."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityEvent, Device, SensorReading

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _bucket(timestamp: datetime) -> str:
    return timestamp.date().isoformat()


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
    end_at = end or now
    start_at = start or end_at - timedelta(days=30)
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
    metrics: dict[str, dict] = {}
    volume: dict[str, int] = {}
    latest: dict[str, dict] = {}
    for row in rows:
        grouped.setdefault(row.sensor_type, []).append({
            "timestamp": row.recorded_at.isoformat(), "value": row.value, "unit": row.unit,
            "device_id": row.device_id, "source": row.source,
        })
        volume[_bucket(row.recorded_at)] = volume.get(_bucket(row.recorded_at), 0) + 1
        metric = metrics.setdefault(row.sensor_type, {"count": 0, "min": row.value, "max": row.value, "sum": 0.0, "unit": row.unit})
        metric["count"] += 1
        metric["min"] = min(metric["min"], row.value)
        metric["max"] = max(metric["max"], row.value)
        metric["sum"] += row.value
        latest[row.sensor_type] = {"value": row.value, "unit": row.unit, "timestamp": row.recorded_at.isoformat(), "source": row.source}
    for key, metric in metrics.items():
        metric["average"] = metric.pop("sum") / metric["count"] if metric["count"] else None
        metric["latest"] = latest[key]

    device_query = select(Device.id, Device.status).where(Device.archived_at.is_(None))
    if project_id is not None:
        device_query = device_query.where(Device.project_id == project_id)
    if device_id is not None:
        device_query = device_query.where(Device.id == device_id)
    status_counts = {"online": 0, "offline": 0, "unknown": 0, "other": 0}
    for _, device_status in db.execute(device_query):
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
                (event.created_at, event.event_type == "device.connected"))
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
                       "coverage_from": coverage_from.isoformat()})

    communication_conditions = [ActivityEvent.event_type == "telemetry.received",
                                ActivityEvent.created_at >= start_at, ActivityEvent.created_at <= end_at]
    if device_id is not None:
        communication_conditions.append(ActivityEvent.device_id == device_id)
    if project_id is not None:
        communication_conditions.append(ActivityEvent.project_id == project_id)
    communication = list(db.scalars(select(ActivityEvent).where(*communication_conditions)).all())
    communications_by_day: dict[str, int] = {}
    for event in communication:
        communications_by_day[_bucket(event.created_at)] = communications_by_day.get(_bucket(event.created_at), 0) + 1

    return {
        "filters": {"start": start_at.isoformat(), "end": end_at.isoformat(), "device_id": device_id, "project_id": project_id},
        "summary": {"total_readings": total, "returned_readings": len(rows), "truncated": total > len(rows),
                    "sensors": metrics, "device_status": status_counts},
        "series": grouped,
        "telemetry_volume": [{"date": day, "count": count} for day, count in sorted(volume.items())],
        "communication_activity": [{"date": day, "count": count} for day, count in sorted(communications_by_day.items())],
        "uptime": uptime,
        "uptime_notice": "Uptime is calculated only from recorded connection transitions; devices without history are unavailable.",
    }
