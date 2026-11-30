"""Sensor reading API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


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
