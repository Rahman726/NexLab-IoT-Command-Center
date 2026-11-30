"""Validated device categories, protocols, statuses, and capabilities."""

from enum import Enum


class DeviceCategory(str, Enum):
    ESP32 = "esp32"
    RASPBERRY_PI = "raspberry_pi"
    ARDUINO = "arduino"
    STM32 = "stm32"
    ROBOTICS = "robotics"
    VEHICLE = "vehicle"
    CUSTOM = "custom"


class ConnectionProtocol(str, Enum):
    MQTT = "mqtt"
    HTTP_REST = "http_rest"
    WEBSOCKET = "websocket"
    BLUETOOTH_CLASSIC = "bluetooth_classic"
    BLE = "ble"
    SERIAL = "serial"
    CUSTOM = "custom"


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    CONNECTING = "connecting"
    ERROR = "error"
    UNKNOWN = "unknown"


class DeviceCapability(str, Enum):
    TEMPERATURE_SENSOR = "temperature_sensor"
    HUMIDITY_SENSOR = "humidity_sensor"
    DISTANCE_SENSOR = "distance_sensor"
    CAMERA = "camera"
    MOTOR_CONTROLLER = "motor_controller"
    RELAY_CONTROLLER = "relay_controller"
    GPS = "gps"
    BATTERY_MONITOR = "battery_monitor"
    OTHER_SENSOR = "other_sensor"


class DeviceMessageType(str, Enum):
    TELEMETRY = "telemetry"
    STATUS = "status"
    HEARTBEAT = "heartbeat"
    EVENT = "event"
