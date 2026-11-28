"""Protocol-level catalog adapters. No broker, HTTP device, BLE, or serial client is started."""

from app.adapters.base import AdapterSpec, SchemaOnlyAdapter
from app.domain.device import ConnectionProtocol, DeviceCategory

_CATEGORIES = list(DeviceCategory)


class GenericMQTTAdapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="mqtt_generic",
        name="Generic MQTT message adapter",
        categories=_CATEGORIES,
        protocols=[ConnectionProtocol.MQTT],
        mode="simulated",
        description="Validates simulated messages only; it does not connect to a broker.",
    )


class GenericHTTPAdapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="http_generic",
        name="Generic HTTP/REST message adapter",
        categories=_CATEGORIES,
        protocols=[ConnectionProtocol.HTTP_REST],
        mode="simulated",
        description="Validates simulated messages only; it does not make HTTP requests to devices.",
    )


class WebSocketAdapterInterface(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="websocket_interface",
        name="WebSocket adapter interface",
        categories=_CATEGORIES,
        protocols=[ConnectionProtocol.WEBSOCKET],
        mode="interface_only",
        description="Message contract only; no external WebSocket device client is implemented.",
    )


class BluetoothAdapterInterface(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="bluetooth_interface",
        name="Bluetooth/BLE adapter interface",
        categories=[DeviceCategory.ARDUINO, DeviceCategory.CUSTOM, DeviceCategory.ROBOTICS],
        protocols=[ConnectionProtocol.BLUETOOTH_CLASSIC, ConnectionProtocol.BLE],
        mode="interface_only",
        description="Protocol registration only; no Bluetooth radio or BLE connection is implemented.",
    )


class SerialAdapterInterface(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="serial_interface",
        name="Serial adapter interface",
        categories=[DeviceCategory.ARDUINO, DeviceCategory.CUSTOM, DeviceCategory.ROBOTICS, DeviceCategory.STM32],
        protocols=[ConnectionProtocol.SERIAL],
        mode="interface_only",
        description="Protocol registration only; no serial port is opened.",
    )
