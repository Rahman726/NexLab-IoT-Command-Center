"""Common message contract shared by future transport adapters."""

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator

from app.domain.device import DeviceMessageType, DeviceStatus
from app.schemas.device import validate_public_metadata


class DeviceMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: int = Field(gt=0)
    project_id: int | None = Field(default=None, gt=0)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    message_type: DeviceMessageType
    telemetry: dict[str, JsonValue] = Field(default_factory=dict)
    status: DeviceStatus | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("metadata")
    @classmethod
    def metadata_has_no_secrets(cls, value: dict[str, Any]) -> dict[str, Any]:
        return validate_public_metadata(value)
