"""Adapter interface and device-credential primitive unit tests."""

import pytest

from app.adapters import ADAPTERS, DeviceAdapter
from app.adapters.boards import ESP32Adapter
from app.adapters.transports import GenericMQTTAdapter
from app.services.device_credentials import issue_credential_material, verify_credential


def test_adapter_classes_implement_contract_without_live_connectors():
    assert all(isinstance(adapter, DeviceAdapter) for adapter in ADAPTERS)
    assert {adapter.spec.id for adapter in ADAPTERS} >= {
        "esp32", "raspberry_pi", "arduino", "stm32", "robotics", "vehicle",
        "custom", "mqtt_generic", "http_generic", "websocket_interface", "bluetooth_interface", "serial_interface",
    }
    assert all(not hasattr(adapter, "connect") for adapter in ADAPTERS)


def test_board_and_simulated_transport_adapters_normalize_standard_message():
    payload = {
        "device_id": 4,
        "project_id": 2,
        "message_type": "telemetry",
        "telemetry": {"temperature_c": 22.4},
        "status": "online",
        "metadata": {"source": "simulated-test"},
    }
    board_message = ESP32Adapter().normalize_message(payload)
    mqtt_message = GenericMQTTAdapter().normalize_message(payload)

    assert board_message.device_id == 4
    assert board_message.project_id == 2
    assert board_message.telemetry["temperature_c"] == 22.4
    assert mqtt_message.message_type.value == "telemetry"
    assert GenericMQTTAdapter.spec.mode == "simulated"

    with pytest.raises(ValueError):
        ESP32Adapter().normalize_message({**payload, "extra": "not allowed"})


def test_per_device_credential_material_stores_only_a_hash():
    credential = issue_credential_material()

    assert credential.secret not in repr(credential)
    assert credential.secret != credential.digest
    assert verify_credential(credential.secret, credential.digest)
    assert not verify_credential("incorrect", credential.digest)
