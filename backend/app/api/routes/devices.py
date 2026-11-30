"""Device endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, DeviceCredential, Project
from app.schemas import DeviceCreate, DeviceDetailsRead, DeviceRead
from app.services.device_credentials import issue_credential_material

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=list[DeviceRead])
def list_devices(
    project_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
) -> list[Device]:
    statement = select(Device).order_by(Device.name)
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


@router.post("/{device_id}/mqtt-credentials", status_code=status.HTTP_201_CREATED)
def provision_mqtt_credential(device_id: int, db: Session = Depends(get_db)) -> dict[str, str | int]:
    """Issue one device token once; the raw token is returned only in this response."""
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    existing = db.scalar(
        select(DeviceCredential.id).where(
            DeviceCredential.device_id == device_id,
            DeviceCredential.purpose == "mqtt_ingest",
            DeviceCredential.revoked_at.is_(None),
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active MQTT credential already exists for this device.",
        )
    material = issue_credential_material()
    db.add(
        DeviceCredential(
            device_id=device_id,
            credential_hash=material.digest,
            credential_prefix=material.prefix,
            purpose="mqtt_ingest",
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    # Deliberately one-time; callers must store this securely on their device.
    return {"device_id": device_id, "credential": material.secret}
