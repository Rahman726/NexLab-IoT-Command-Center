"""Combined device overview response."""

from pydantic import BaseModel

from app.schemas.activity import ActivityRead
from app.schemas.alert import AlertRead
from app.schemas.device import DeviceDetailsRead
from app.schemas.sensor_reading import SensorReadingRead


class DeviceOverviewRead(BaseModel):
    device: DeviceDetailsRead
    adapter: dict[str, str | None]
    latest_telemetry: list[SensorReadingRead]
    readings: list[SensorReadingRead]
    alerts: list[AlertRead]
    connection_history: list[ActivityRead]
