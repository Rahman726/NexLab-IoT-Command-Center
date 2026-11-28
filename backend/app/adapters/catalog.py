"""Adapter descriptors exposed by the local development API."""

from app.adapters.base import AdapterSpec
from app.adapters.boards import ArduinoAdapter, ESP32Adapter, RaspberryPiAdapter, RoboticsAdapter, STM32Adapter, VehicleAdapter
from app.adapters.custom import CustomAdapterInterface
from app.adapters.transports import (
    BluetoothAdapterInterface,
    GenericHTTPAdapter,
    GenericMQTTAdapter,
    SerialAdapterInterface,
    WebSocketAdapterInterface,
)

ADAPTERS = (
    ESP32Adapter(),
    RaspberryPiAdapter(),
    ArduinoAdapter(),
    STM32Adapter(),
    RoboticsAdapter(),
    VehicleAdapter(),
    CustomAdapterInterface(),
    GenericMQTTAdapter(),
    GenericHTTPAdapter(),
    WebSocketAdapterInterface(),
    BluetoothAdapterInterface(),
    SerialAdapterInterface(),
)


def adapter_specs() -> list[AdapterSpec]:
    return [adapter.spec for adapter in ADAPTERS]
