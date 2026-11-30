"""MQTT connection lifecycle, authentication, validation, persistence and fanout."""

import asyncio
import json
from socket import socket

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.models import DeviceCredential
from app.services.device_credentials import issue_credential_material
from app.services.mqtt_ingestion import MQTTMessageRejected


class FakeMQTTClient:
    def __init__(self):
        self.subscriptions = []
        self.started = False
        self.stopped = False
        self.username = None

    def username_pw_set(self, username, password):
        self.username = (username, password)

    def reconnect_delay_set(self, **kwargs):
        self.reconnect_delay = kwargs

    def connect_async(self, host, port, keepalive):
        self.address = (host, port, keepalive)

    def loop_start(self):
        self.started = True

    def subscribe(self, topic, qos):
        self.subscriptions.append((topic, qos))

    def disconnect(self):
        self.stopped = True

    def loop_stop(self):
        self.stopped = True


def _create_device_and_credential(client, project_id=None):
    device = client.post(
        "/api/devices",
        json={"name": "MQTT test sensor", "project_id": project_id, "status": "offline"},
    )
    assert device.status_code == 201
    material = issue_credential_material()
    with client.app.state.session_factory() as session:
        session.add(DeviceCredential(
            device_id=device.json()["id"],
            credential_hash=material.digest,
            credential_prefix=material.prefix,
            purpose="mqtt_ingest",
        ))
        session.commit()
    return device.json(), material.secret


def _payload(device, token, telemetry=None, **overrides):
    message = {
        "device_id": device["id"],
        "project_id": device["project_id"],
        "message_type": "telemetry",
        "telemetry": telemetry or {"temperature_c": 22.6, "humidity_percent": 48},
        "status": "online",
        "metadata": {"source": "mqtt-simulation-test"},
    }
    message.update(overrides)
    return json.dumps({"credential": token, "message": message}).encode()


def test_mqtt_status_does_not_expose_broker_credentials():
    app = create_app("sqlite:///:memory:", seed_data=False, mqtt_enabled=False)
    with TestClient(app) as client:
        response = client.get("/api/mqtt/status")
    assert response.status_code == 200
    assert response.json()["state"] == "disabled"
    assert "password" not in response.text and "username" not in response.text


def test_mqtt_client_starts_non_blocking_and_subscribes_to_device_topics():
    fake = FakeMQTTClient()
    app = create_app(
        "sqlite:///:memory:", seed_data=False, mqtt_enabled=True,
        mqtt_client_factory=lambda: fake,
    )
    with TestClient(app) as client:
        assert fake.started
        assert fake.address == ("127.0.0.1", 1883, 30)
        fake.on_connect(fake, None, {}, 0, None)
        assert client.get("/api/mqtt/status").json()["connected"] is True
        assert client.get("/api/activity", params={"event_type": "mqtt.connected"}).json()["total"] == 1
        assert fake.subscriptions == [
            ("nexlab/devices/+/telemetry", 1), ("nexlab/devices/+/status", 1),
        ]
        app.state.mqtt_service._on_disconnect(fake, None, {}, 1, None)
        assert client.get("/api/activity", params={"event_type": "mqtt.disconnected"}).json()["total"] == 1
    assert fake.stopped


def test_real_mqtt_client_attempt_does_not_block_fastapi_when_broker_is_absent(monkeypatch):
    with socket() as probe:
        probe.bind(("127.0.0.1", 0))
        unused_port = probe.getsockname()[1]
    monkeypatch.setattr("app.main.MQTT_BROKER_PORT", unused_port)
    app = create_app("sqlite:///:memory:", seed_data=False, mqtt_enabled=True)
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        status = client.get("/api/mqtt/status").json()
        assert status["enabled"] is True
        assert status["state"] in {"connecting", "error", "disconnected"}


def test_valid_simulated_mqtt_telemetry_is_authenticated_persisted_and_broadcast(monkeypatch):
    app = create_app("sqlite:///:memory:", seed_data=False, mqtt_enabled=False)
    emitted = []

    async def capture(event):
        emitted.append(event)

    monkeypatch.setattr("app.services.mqtt_ingestion.sensor_connections.broadcast", capture)
    with TestClient(app) as client:
        device, token = _create_device_and_credential(client)
        accepted = asyncio.run(
            app.state.mqtt_service.ingestion.handle_message(
                f"nexlab/devices/{device['id']}/telemetry", _payload(device, token)
            )
        )
        assert accepted is True
        readings = client.get("/api/sensors/readings", params={"device_id": device["id"]}).json()
        assert {reading["sensor_type"] for reading in readings} == {"temperature", "humidity"}
        assert {reading["source"] for reading in readings} == {"mqtt"}
        assert len(emitted) == 2
        assert all(event["type"] == "sensor_reading.created" for event in emitted)
        telemetry_activity = client.get("/api/activity", params={
            "device_id": device["id"], "event_type": "telemetry.received",
        }).json()
        assert telemetry_activity["total"] == 1
        assert telemetry_activity["items"][0]["source"] == "mqtt"
        assert client.get("/api/activity", params={
            "device_id": device["id"], "event_type": "device.connected",
        }).json()["total"] == 1
        saved_device = client.get(f"/api/devices/{device['id']}").json()
        assert saved_device["status"] == "online"
        assert saved_device["last_seen_at"] is not None


def test_unknown_unauthorized_malformed_and_topic_mismatch_messages_are_rejected():
    app = create_app("sqlite:///:memory:", seed_data=False, mqtt_enabled=False)
    with TestClient(app) as client:
        device, token = _create_device_and_credential(client)
        ingestion = app.state.mqtt_service.ingestion

        async def reject(topic, payload):
            with pytest.raises(MQTTMessageRejected):
                await ingestion.handle_message(topic, payload)

        wrong_token = _payload(device, "not-the-device-token")
        asyncio.run(reject(f"nexlab/devices/{device['id']}/telemetry", wrong_token))
        malformed = b'{"credential":"x","message":'
        asyncio.run(reject(f"nexlab/devices/{device['id']}/telemetry", malformed))
        mismatched = _payload(device, token, device_id=device["id"] + 1)
        asyncio.run(reject(f"nexlab/devices/{device['id']}/telemetry", mismatched))
        unknown = dict(device, id=987654)
        asyncio.run(reject("nexlab/devices/987654/telemetry", _payload(unknown, token)))
        invalid_metric = _payload(device, token, telemetry={"temperature_c": float("nan")})
        asyncio.run(reject(f"nexlab/devices/{device['id']}/telemetry", invalid_metric))
        asyncio.run(reject(f"nexlab/devices/{device['id']}/telemetry", b" " * 65_537))
        assert client.get("/api/sensors/readings").json() == []


def test_mqtt_credentials_never_appear_in_device_responses():
    app = create_app("sqlite:///:memory:", seed_data=False, mqtt_enabled=False)
    with TestClient(app) as client:
        device, token = _create_device_and_credential(client)
        assert token not in client.get(f"/api/devices/{device['id']}").text
        assert token not in client.get("/api/devices").text
