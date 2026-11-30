"""Device endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.orm import Session

from app.database import get_db
from app.adapters import adapter_specs
from app.models import ActivityEvent, Alert, Device, DeviceCredential, Project, SensorReading
from app.schemas import (ActivityRead, AlertRead, DeviceCreate, DeviceDetailsRead, DeviceOverviewRead,
                         DeviceRead, DeviceUpdate, SensorReadingRead)
from app.services.activity import record_activity
from app.services.datetime_utils import as_utc

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=list[DeviceRead])
def list_devices(
    project_id: int | None = Query(default=None, gt=0),
    include_archived: bool = False,
    db: Session = Depends(get_db),
) -> list[Device]:
    statement = select(Device).order_by(Device.name)
    if not include_archived:
        statement = statement.where(Device.archived_at.is_(None))
    if project_id is not None:
        statement = statement.where(Device.project_id == project_id)
    return list(db.scalars(statement).all())


@router.post("", response_model=DeviceRead, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate, db: Session = Depends(get_db)) -> Device:
    if payload.project_id is not None:
        project_exists = db.scalar(select(Project.id).where(Project.id == payload.project_id))
        if project_exists is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    device = Device(
        project_id=payload.project_id,
        name=payload.name,
        device_type=payload.device_type,
        category=payload.category.value,
        manufacturer=payload.manufacturer,
        model=payload.model,
        connection_protocol=payload.connection_protocol.value,
        status=payload.status.value,
        metadata_json=payload.metadata,
        capabilities=[capability.value for capability in payload.capabilities],
        location=payload.location,
    )
    db.add(device)
    db.flush()
    record_activity(db, "device.registered", f"Device {device.name} was registered.",
                    device_id=device.id, project_id=device.project_id, source="api")
    db.commit()
    db.refresh(device)
    return device


@router.get("/{device_id}", response_model=DeviceDetailsRead)
def get_device(device_id: int, db: Session = Depends(get_db)) -> Device:
    device = db.scalar(
        select(Device).options(selectinload(Device.project)).where(Device.id == device_id)
    )
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    return device


@router.get("/{device_id}/overview", response_model=DeviceOverviewRead)
def get_device_overview(
    device_id: int,
    request: Request,
    start: datetime | None = None,
    end: datetime | None = None,
    db: Session = Depends(get_db),
) -> dict:
    device = db.scalar(select(Device).options(selectinload(Device.project)).where(Device.id == device_id))
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found.")
    if start:
        start = as_utc(start)
    if end:
        end = as_utc(end)
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="Start date must be before end date.")
    spec_by_id = {spec.id: spec for spec in adapter_specs()}
    if device.connection_protocol == "mqtt":
        broker_status = request.app.state.mqtt_service.status()
        has_credential = db.scalar(select(DeviceCredential.id).where(
            DeviceCredential.device_id == device.id,
            DeviceCredential.purpose == "mqtt_ingest",
            DeviceCredential.revoked_at.is_(None),
        ).limit(1)) is not None
        adapter = {
            "id": "mqtt_ingestion",
            "name": "Authenticated MQTT telemetry subscriber",
            "mode": "ready" if broker_status["connected"] and has_credential else "disconnected" if broker_status["enabled"] else "not_configured",
            "description": "Broker ingestion is active only when configured and connected; this does not certify a particular physical board.",
        }
    else:
        adapter_id = device.category
        spec = spec_by_id.get(adapter_id)
        adapter = ({"id": spec.id, "name": spec.name, "mode": spec.mode, "description": spec.description}
                   if spec else {"id": adapter_id, "name": "No adapter catalog entry", "mode": "not_configured", "description": None})

    statement = select(SensorReading).where(SensorReading.device_id == device_id).order_by(
        SensorReading.recorded_at.desc(), SensorReading.id.desc())
    if start:
        statement = statement.where(SensorReading.recorded_at >= start)
    if end:
        statement = statement.where(SensorReading.recorded_at <= end)
    readings = list(db.scalars(statement.limit(50)).all())
    latest_by_sensor: dict[str, SensorReading] = {}
    for reading in readings:
        latest_by_sensor.setdefault(reading.sensor_type, reading)
    alerts = list(db.scalars(select(Alert).where(Alert.device_id == device_id).order_by(Alert.created_at.desc()).limit(20)).all())
    transitions = list(db.scalars(select(ActivityEvent).where(
        ActivityEvent.device_id == device_id,
        ActivityEvent.event_type.in_(["device.connected", "device.disconnected"]),
    ).order_by(ActivityEvent.created_at.desc(), ActivityEvent.id.desc()).limit(50)).all())
    return {
        "device": device,
        "adapter": adapter,
        "latest_telemetry": list(latest_by_sensor.values()),
        "readings": readings,
        "alerts": alerts,
        "connection_history": transitions,
    }


@router.patch("/{device_id}", response_model=DeviceRead)
def update_device(device_id: int, payload: DeviceUpdate, db: Session = Depends(get_db)) -> Device:
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found.")

    changes = payload.model_dump(exclude_unset=True)
    for field in ("name", "device_type", "category", "connection_protocol", "status", "metadata", "capabilities"):
        if field in changes and changes[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null.")
    if "project_id" in changes and changes["project_id"] is not None:
        project_exists = db.scalar(select(Project.id).where(Project.id == changes["project_id"]))
        if project_exists is None:
            raise HTTPException(status_code=404, detail="Project not found.")

    old_status = device.status
    changed_fields = []
    for field, value in changes.items():
        prior = device.metadata_json if field == "metadata" else getattr(device, field, None)
        if field == "metadata":
            device.metadata_json = value
        elif field == "capabilities" and value is not None:
            device.capabilities = [item.value for item in value]
        elif field in {"category", "connection_protocol", "status"} and value is not None:
            setattr(device, field, value.value)
        else:
            setattr(device, field, value)
        normalized = value.value if hasattr(value, "value") else [item.value for item in value] if field == "capabilities" and value is not None else value
        if prior != normalized:
            changed_fields.append(field)
    if changed_fields:
        record_activity(db, "device.edited", f"Device {device.name} details were updated.",
                        device_id=device.id, project_id=device.project_id, source="api")
    if old_status != device.status:
        record_activity(db, "device.status_changed", f"Device {device.name} status changed to {device.status}.",
                        device_id=device.id, project_id=device.project_id, source="api")
    db.commit()
    db.refresh(device)
    return device


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_device(device_id: int, db: Session = Depends(get_db)) -> Response:
    """Archive a device without deleting its telemetry, alerts, or credentials."""
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found.")
    if device.archived_at is None:
        device.archived_at = datetime.now(timezone.utc)
        record_activity(db, "device.archived", f"Device {device.name} was archived; its readings were retained.",
                        device_id=device.id, project_id=device.project_id, source="api")
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{device_id}/restore", response_model=DeviceRead)
def restore_device(device_id: int, db: Session = Depends(get_db)) -> Device:
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found.")
    device.archived_at = None
    record_activity(db, "device.restored", f"Device {device.name} was restored to the active registry.",
                    device_id=device.id, project_id=device.project_id, source="api")
    db.commit()
    db.refresh(device)
    return device
