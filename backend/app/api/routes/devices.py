"""Device endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, Project
from app.schemas import DeviceCreate, DeviceDetailsRead, DeviceRead, DeviceUpdate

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

    for field, value in changes.items():
        if field == "metadata":
            device.metadata_json = value
        elif field == "capabilities" and value is not None:
            device.capabilities = [item.value for item in value]
        elif field in {"category", "connection_protocol", "status"} and value is not None:
            setattr(device, field, value.value)
        else:
            setattr(device, field, value)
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
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{device_id}/restore", response_model=DeviceRead)
def restore_device(device_id: int, db: Session = Depends(get_db)) -> Device:
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found.")
    device.archived_at = None
    db.commit()
    db.refresh(device)
    return device
