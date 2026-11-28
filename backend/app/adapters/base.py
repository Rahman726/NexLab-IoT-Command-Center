"""Adapter contract for future transport integrations."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict

from app.domain.device import ConnectionProtocol, DeviceCategory
from app.schemas.device_message import DeviceMessage


class AdapterSpec(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    id: str
    name: str
    categories: list[DeviceCategory]
    protocols: list[ConnectionProtocol]
    mode: Literal["interface_only", "simulated"]
    description: str


class DeviceAdapter(ABC):
    """Custom adapter interface: normalize a standard message without opening a transport."""

    spec: ClassVar[AdapterSpec]

    @abstractmethod
    def normalize_message(self, payload: Mapping[str, Any]) -> DeviceMessage:
        """Validate and return the common message shape; implementations do not connect hardware."""


class SchemaOnlyAdapter(DeviceAdapter):
    """Base for catalog entries that only validate the universal message contract."""

    def normalize_message(self, payload: Mapping[str, Any]) -> DeviceMessage:
        return DeviceMessage.model_validate(payload)
