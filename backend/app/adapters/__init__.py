"""Interface-only and simulated device adapters; no hardware transports run here."""

from app.adapters.catalog import ADAPTERS, adapter_specs
from app.adapters.base import AdapterSpec, DeviceAdapter

__all__ = ["ADAPTERS", "AdapterSpec", "DeviceAdapter", "adapter_specs"]
