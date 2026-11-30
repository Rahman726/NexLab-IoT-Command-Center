"""Run an end-to-end local MQTT → SQLite → WebSocket smoke test."""

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
import paho.mqtt.client as mqtt
from websockets.sync.client import connect as websocket_connect

BACKEND = Path(__file__).resolve().parents[1]
PROJECT = BACKEND.parent
PYTHON = BACKEND / ".venv" / "Scripts" / "python.exe"
API = os.getenv("NEXLAB_API_URL", "http://127.0.0.1:8003")
BROKER = os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))


def publish_raw(topic: str, payload: dict) -> None:
    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    client.connect(BROKER, PORT, keepalive=15)
    client.loop_start()
    info = client.publish(topic, json.dumps(payload), qos=1, retain=False)
    info.wait_for_publish(timeout=5)
    client.disconnect()
    client.loop_stop()
    if info.rc != mqtt.MQTT_ERR_SUCCESS:
        raise RuntimeError("Local MQTT publish failed.")


def main() -> int:
    with httpx.Client(base_url=API, timeout=8) as api:
        mqtt_state = api.get("/api/mqtt/status").raise_for_status().json()
        if not mqtt_state.get("connected"):
            raise RuntimeError("Backend MQTT subscriber is not connected to its broker.")

        created = api.post("/api/devices", json={
            "name": "MQTT E2E Test Sensor " + datetime.now().strftime("%Y%m%d-%H%M%S"),
            "device_type": "environmental_sensor",
            "category": "custom",
            "connection_protocol": "mqtt",
            "status": "offline",
            "capabilities": ["temperature_sensor", "humidity_sensor"],
        })
        created.raise_for_status()
        device = created.json()

        provisioned = subprocess.run(
            [str(PYTHON), "scripts/provision_mqtt_credential.py", "--device-id", str(device["id"])],
            cwd=BACKEND, capture_output=True, text=True, check=True,
        )
        credential = json.loads(provisioned.stdout)["credential"]

        with websocket_connect("ws://127.0.0.1:8003/ws/sensors", open_timeout=5) as socket:
            publisher_env = dict(os.environ)
            publisher_env["NEXLAB_DEVICE_ID"] = str(device["id"])
            publisher_env["NEXLAB_DEVICE_CREDENTIAL"] = credential
            published = subprocess.run(
                [str(PYTHON), "scripts/mqtt_simulator.py"],
                cwd=BACKEND, env=publisher_env, capture_output=True, text=True,
                timeout=15, check=True,
            )

            events = []
            while len(events) < 2:
                event = json.loads(socket.recv(timeout=10))
                data = event.get("data", {})
                if (
                    event.get("type") == "sensor_reading.created"
                    and data.get("device_id") == device["id"]
                    and data.get("source") == "mqtt"
                ):
                    events.append(data)

        rows = api.get("/api/sensors/readings", params={"device_id": device["id"]})
        rows.raise_for_status()
        readings = rows.json()
        detail = api.get(f"/api/devices/{device['id']}")
        detail.raise_for_status()
        if len(readings) < 2 or {row["source"] for row in readings} != {"mqtt"}:
            raise RuntimeError("Expected MQTT readings were not stored in SQLite.")
        if detail.json()["status"] != "online":
            raise RuntimeError("Telemetry did not update the device status.")

        # Send both invalid credential and unknown device samples to the real local broker.
        message = {
            "device_id": device["id"],
            "project_id": device["project_id"],
            "message_type": "telemetry",
            "telemetry": {"temperature_c": 99.1},
            "status": "online",
            "metadata": {"source": "negative-e2e-check"},
        }
        publish_raw(
            f"nexlab/devices/{device['id']}/telemetry",
            {"credential": "invalid-test-credential", "message": message},
        )
        unknown = dict(message, device_id=device["id"] + 1000000, project_id=None)
        publish_raw(
            f"nexlab/devices/{unknown['device_id']}/telemetry",
            {"credential": credential, "message": unknown},
        )
        time.sleep(0.5)
        after = api.get("/api/sensors/readings", params={"device_id": device["id"]})
        after.raise_for_status()
        if len(after.json()) != len(readings):
            raise RuntimeError("An invalid/unknown message unexpectedly created a reading.")

    print("broker: connected to 127.0.0.1:1883")
    print("publisher:", published.stdout.strip())
    print("device:", device["id"], device["name"])
    print("SQLite:", [(row["sensor_type"], row["value"], row["unit"], row["source"]) for row in readings])
    print("WebSocket:", [(event["sensor_type"], event["source"]) for event in events])
    print("negative broker messages: invalid credential and unknown device produced no saved rows")
    print("device status:", detail.json()["status"])
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        # Avoid printing exception details from helpers that may contain payload data.
        print(f"MQTT end-to-end check failed: {type(exc).__name__}", file=sys.stderr)
        raise SystemExit(1)
