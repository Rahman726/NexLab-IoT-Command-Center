"""Device API schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DeviceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    project_id: int | None = Field(default=None, gt=0)
    name: str = Field(min_length=1, max_length=100)
    device_type: str = Field(default="sensor", min_length=1, max_length=50)
    location: str | None = Field(default=None, max_length=160)
    status: Literal["online", "offline"] = "offline"


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int | None
    name: str
    device_type: str
    location: str | None
    status: str
    created_at: datetime
