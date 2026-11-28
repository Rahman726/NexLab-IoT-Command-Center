"""Registry option and adapter-interface catalog endpoints."""

from fastapi import APIRouter

from app.adapters import adapter_specs
from app.domain.device import ConnectionProtocol, DeviceCapability, DeviceCategory, DeviceStatus

router = APIRouter(tags=["device registry"])


def _options(enum_type: type) -> list[dict[str, str]]:
    return [
        {"value": item.value, "label": item.name.replace("_", " ").title()}
        for item in enum_type
    ]


@router.get("/adapters")
def list_adapter_interfaces() -> list[dict]:
    """Return adapter descriptors; this does not establish any device connection."""
    return [spec.model_dump(mode="json") for spec in adapter_specs()]


@router.get("/device-options")
def get_device_options() -> dict[str, list[dict[str, str]]]:
    """Options used by the device-registration form."""
    return {
        "categories": _options(DeviceCategory),
        "protocols": _options(ConnectionProtocol),
        "statuses": _options(DeviceStatus),
        "capabilities": _options(DeviceCapability),
    }
