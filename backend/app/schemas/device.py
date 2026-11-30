"""Device registry request and response schemas."""

import re
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.device import ConnectionProtocol, DeviceCapability, DeviceCategory, DeviceStatus

_SENSITIVE_KEY = re.compile(r"(?:secret|password|token|credential|api[_-]?key|private[_-]?key)", re.I)


def validate_public_metadata(value: dict[str, Any]) -> dict[str, Any]:
    """Reject credential-like metadata keys before values can be persisted or returned."""
    def visit(node: Any) -> None:
        if isinstance(node, dict):
            for key, nested in node.items():
                if _SENSITIVE_KEY.search(str(key)):
                    raise ValueError("Metadata cannot contain credentials or secret fields.")
                visit(nested)
        elif isinstance(node, list):
            for nested in node:
                visit(nested)

    visit(value)
    return value


def redact_sensitive_metadata(value: dict[str, Any]) -> dict[str, Any]:
    """Drop credential-like keys from legacy/internal records before response serialization."""
    def clean(node: Any) -> Any:
        if isinstance(node, dict):
            return {
                key: clean(nested)
                for key, nested in node.items()
                if not _SENSITIVE_KEY.search(str(key))
            }
        if isinstance(node, list):
            return [clean(nested) for nested in node]
        return node

    return clean(value) if isinstance(value, dict) else {}


class DeviceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    project_id: int | None = Field(default=None, gt=0)
    name: str = Field(min_length=1, max_length=100)
    device_type: str = Field(default="sensor", min_length=1, max_length=50)
    category: DeviceCategory = DeviceCategory.CUSTOM
    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    connection_protocol: ConnectionProtocol = ConnectionProtocol.CUSTOM
    status: DeviceStatus = DeviceStatus.OFFLINE
    metadata: dict[str, Any] = Field(default_factory=dict)
    capabilities: list[DeviceCapability] = Field(default_factory=list, max_length=16)
    location: str | None = Field(default=None, max_length=160)

    @field_validator("metadata")
    @classmethod
    def metadata_has_no_secrets(cls, value: dict[str, Any]) -> dict[str, Any]:
        return validate_public_metadata(value)

    @field_validator("capabilities")
    @classmethod
    def capabilities_are_unique(cls, value: list[DeviceCapability]) -> list[DeviceCapability]:
        if len(value) != len(set(value)):
            raise ValueError("Capabilities must be unique.")
        return value


class DeviceUpdate(BaseModel):
    """Partial device update. Omitted fields keep their persisted values."""

    model_config = ConfigDict(str_strip_whitespace=True)

    project_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    device_type: str | None = Field(default=None, min_length=1, max_length=50)
    category: DeviceCategory | None = None
    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    connection_protocol: ConnectionProtocol | None = None
    status: DeviceStatus | None = None
    metadata: dict[str, Any] | None = None
    capabilities: list[DeviceCapability] | None = Field(default=None, max_length=16)
    location: str | None = Field(default=None, max_length=160)

    @field_validator("metadata")
    @classmethod
    def metadata_has_no_secrets(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        return validate_public_metadata(value) if value is not None else value

    @field_validator("capabilities")
    @classmethod
    def capabilities_are_unique(cls, value: list[DeviceCapability] | None) -> list[DeviceCapability] | None:
        if value is not None and len(value) != len(set(value)):
            raise ValueError("Capabilities must be unique.")
        return value


class ProjectSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int | None
    name: str
    device_type: str
    category: DeviceCategory
    manufacturer: str | None
    model: str | None
    connection_protocol: ConnectionProtocol
    status: DeviceStatus
    metadata: dict[str, Any] = Field(validation_alias="metadata_json")
    capabilities: list[DeviceCapability]
    location: str | None
    created_at: datetime
    last_seen_at: datetime | None = None
    archived_at: datetime | None = None

    @field_validator("created_at", "last_seen_at", "archived_at")
    @classmethod
    def timestamps_are_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

    @field_validator("metadata", mode="before")
    @classmethod
    def redact_metadata_before_response(cls, value: dict[str, Any]) -> dict[str, Any]:
        return redact_sensitive_metadata(value)


class DeviceDetailsRead(DeviceRead):
    project: ProjectSummary | None = None
