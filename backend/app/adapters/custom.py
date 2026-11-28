"""Extension point for project-specific adapters; this class performs validation only."""

from app.adapters.base import AdapterSpec, SchemaOnlyAdapter
from app.domain.device import ConnectionProtocol, DeviceCategory


class CustomAdapterInterface(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="custom",
        name="Custom adapter interface",
        categories=[DeviceCategory.CUSTOM],
        protocols=[ConnectionProtocol.CUSTOM],
        mode="interface_only",
        description="Implement this interface for a project-specific message mapper; no transport is provided.",
    )
