"""Board/family adapter interfaces. These classes do not connect to physical devices."""

from app.adapters.base import AdapterSpec, SchemaOnlyAdapter
from app.domain.device import ConnectionProtocol, DeviceCategory


class ESP32Adapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="esp32",
        name="ESP32 adapter interface",
        categories=[DeviceCategory.ESP32],
        protocols=[ConnectionProtocol.MQTT, ConnectionProtocol.HTTP_REST, ConnectionProtocol.WEBSOCKET],
        mode="interface_only",
        description="Registration and common-message interface only; no ESP32 connection is implemented.",
    )


class RaspberryPiAdapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="raspberry_pi",
        name="Raspberry Pi adapter interface",
        categories=[DeviceCategory.RASPBERRY_PI],
        protocols=[ConnectionProtocol.MQTT, ConnectionProtocol.HTTP_REST, ConnectionProtocol.WEBSOCKET, ConnectionProtocol.SERIAL],
        mode="interface_only",
        description="Registration and common-message interface only; no Raspberry Pi connection is implemented.",
    )


class ArduinoAdapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="arduino",
        name="Arduino adapter interface",
        categories=[DeviceCategory.ARDUINO],
        protocols=[ConnectionProtocol.MQTT, ConnectionProtocol.SERIAL, ConnectionProtocol.BLUETOOTH_CLASSIC, ConnectionProtocol.BLE],
        mode="interface_only",
        description="Registration and common-message interface only; no Arduino connection is implemented.",
    )


class STM32Adapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="stm32",
        name="STM32 adapter interface",
        categories=[DeviceCategory.STM32],
        protocols=[ConnectionProtocol.MQTT, ConnectionProtocol.SERIAL],
        mode="interface_only",
        description="Registration and common-message interface only; no STM32 connection is implemented.",
    )


class RoboticsAdapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="robotics",
        name="Robotics adapter interface",
        categories=[DeviceCategory.ROBOTICS],
        protocols=[ConnectionProtocol.MQTT, ConnectionProtocol.WEBSOCKET, ConnectionProtocol.SERIAL],
        mode="interface_only",
        description="Metadata and telemetry interface only; no movement or flight-control commands are provided.",
    )


class VehicleAdapter(SchemaOnlyAdapter):
    spec = AdapterSpec(
        id="vehicle",
        name="Vehicle adapter interface",
        categories=[DeviceCategory.VEHICLE],
        protocols=[ConnectionProtocol.MQTT, ConnectionProtocol.HTTP_REST, ConnectionProtocol.SERIAL],
        mode="interface_only",
        description="Registry interface only; no vehicle movement or control functions are provided.",
    )
