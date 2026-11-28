"""Device endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, Project
from app.schemas import DeviceCreate, DeviceRead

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

    device = Device(**payload.model_dump())
    db.add(device)
    db.commit()
    db.refresh(device)
    return device
