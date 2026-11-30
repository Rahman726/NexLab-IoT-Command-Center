"""Sensor reading endpoints and development WebSocket stream."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, SensorReading
from app.schemas import SensorReadingCreate, SensorReadingRead
from app.services.websocket_manager import sensor_connections
from app.services.activity import record_activity
from app.services.datetime_utils import as_utc

router = APIRouter(prefix="/sensors", tags=["sensors"])
websocket_router = APIRouter(tags=["websockets"])


@router.get("/readings", response_model=list[SensorReadingRead])
def list_sensor_readings(
    device_id: int | None = Query(default=None, gt=0),
    sensor_type: str | None = Query(default=None, min_length=1, max_length=50),
    limit: int = Query(default=100, ge=1, le=500),
    start: datetime | None = None,
    end: datetime | None = None,
    db: Session = Depends(get_db),
) -> list[SensorReading]:
    if start:
        start = as_utc(start)
    if end:
        end = as_utc(end)
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="Start date must be before end date.")
    statement = select(SensorReading).order_by(SensorReading.recorded_at.desc()).limit(limit)
    if device_id is not None:
        statement = statement.where(SensorReading.device_id == device_id)
    if sensor_type is not None:
        statement = statement.where(SensorReading.sensor_type == sensor_type)
    if start:
        statement = statement.where(SensorReading.recorded_at >= start)
    if end:
        statement = statement.where(SensorReading.recorded_at <= end)
    return list(db.scalars(statement).all())


@router.post(
    "/readings",
    response_model=SensorReadingRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_sensor_reading(
    payload: SensorReadingCreate,
    db: Session = Depends(get_db),
) -> SensorReading:
    device_exists = db.scalar(select(Device.id).where(Device.id == payload.device_id))
    if device_exists is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")

    reading = SensorReading(
        **payload.model_dump(exclude={"recorded_at"}),
        recorded_at=as_utc(payload.recorded_at) if payload.recorded_at else datetime.now(timezone.utc),
    )
    device = db.get(Device, payload.device_id)
    device.last_seen_at = reading.recorded_at
    db.add(reading)
    record_activity(db, "telemetry.received", f"{reading.sensor_type} telemetry received for {device.name}.",
                    device_id=device.id, project_id=device.project_id, source=reading.source,
                    created_at=reading.recorded_at)
    db.commit()
    db.refresh(reading)

    response = SensorReadingRead.model_validate(reading)
    await sensor_connections.broadcast(
        {
            "type": "sensor_reading.created",
            "data": response.model_dump(mode="json"),
        }
    )
    return reading


@websocket_router.websocket("/ws/sensors")
async def sensor_updates(websocket: WebSocket) -> None:
    await sensor_connections.connect(websocket)
    try:
        while True:
            # Keep the connection open; client messages are intentionally not commands.
            await websocket.receive_text()
    except WebSocketDisconnect:
        await sensor_connections.disconnect(websocket)
