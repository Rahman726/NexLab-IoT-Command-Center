"""Alert API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int | None
    title: str
    message: str
    severity: str
    status: str
    created_at: datetime
