"""Alert API schemas."""

from datetime import datetime

from typing import Literal

from pydantic import BaseModel, ConfigDict


class AlertStatusUpdate(BaseModel):
    status: Literal["open", "acknowledged", "resolved"]


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int | None
    title: str
    message: str
    severity: str
    status: str
    created_at: datetime
