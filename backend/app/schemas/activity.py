"""Activity history response contracts."""

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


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

    @field_validator("timestamp")
    @classmethod
    def timestamp_is_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class ActivityPage(BaseModel):
    items: list[ActivityRead]
    total: int
    limit: int
    offset: int
