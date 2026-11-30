"""Sensor reading API schemas."""

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SensorReadingCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    device_id: int = Field(gt=0)
    sensor_type: str = Field(min_length=1, max_length=50)
    value: float = Field(allow_inf_nan=False)
    unit: str = Field(min_length=1, max_length=16)
    recorded_at: datetime | None = None


class SensorReadingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int
    sensor_type: str
    value: float
    unit: str
    recorded_at: datetime
    source: str = "api"

    @field_validator("recorded_at")
    @classmethod
    def recorded_at_is_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
