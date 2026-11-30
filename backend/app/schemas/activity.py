"""Activity history response contracts."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    description: str
    device_id: int | None
    project_id: int | None
    timestamp: datetime = Field(validation_alias="created_at")
    severity: str | None
    source: str


class ActivityPage(BaseModel):
    items: list[ActivityRead]
    total: int
    limit: int
    offset: int
