"""Alert API schemas."""

from datetime import datetime, timezone

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AlertStatusUpdate(BaseModel):
    status: Literal["open", "acknowledged", "resolved"]


class AlertCreate(BaseModel):
    device_id: int | None = Field(default=None, gt=0)
    title: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=2000)
    severity: Literal["info", "warning", "critical"] = "info"


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int | None
    title: str
    message: str
    severity: str
    status: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def created_at_is_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
