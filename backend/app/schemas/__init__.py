"""Pydantic request and response schemas."""

from app.schemas.alert import AlertRead, AlertStatusUpdate
from app.schemas.device import DeviceCreate, DeviceDetailsRead, DeviceRead, DeviceUpdate
from app.schemas.device_message import DeviceMessage
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.schemas.sensor_reading import SensorReadingCreate, SensorReadingRead

__all__ = [
    "AlertRead",
    "AlertStatusUpdate",
    "DeviceCreate",
    "DeviceDetailsRead",
    "DeviceMessage",
    "DeviceRead",
    "DeviceUpdate",
    "ProjectCreate",
    "ProjectRead",
    "ProjectUpdate",
    "SensorReadingCreate",
    "SensorReadingRead",
]
