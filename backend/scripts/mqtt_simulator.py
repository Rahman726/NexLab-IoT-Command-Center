"""Publish one development telemetry/status message to a registered device."""

import json
import os
import sys

import paho.mqtt.client as mqtt


def main() -> int:
    device_id = os.getenv("NEXLAB_DEVICE_ID")
    credential = os.getenv("NEXLAB_DEVICE_CREDENTIAL")
    if not device_id or not credential:
        print("Set NEXLAB_DEVICE_ID and NEXLAB_DEVICE_CREDENTIAL first.", file=sys.stderr)
        return 2

    host = os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
    port = int(os.getenv("MQTT_BROKER_PORT", "1883"))
    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    username = os.getenv("MQTT_USERNAME")
    if username:
        client.username_pw_set(username, os.getenv("MQTT_PASSWORD", ""))
    if os.getenv("MQTT_TLS_ENABLED", "false").lower() in {"1", "true", "yes", "on"}:
        client.tls_set(ca_certs=os.getenv("MQTT_TLS_CA_CERTS") or None)

    client.connect(host, port, keepalive=30)
    client.loop_start()
    message = {
        "device_id": int(device_id),
        "project_id": int(os.environ["NEXLAB_PROJECT_ID"]) if os.getenv("NEXLAB_PROJECT_ID") else None,
        "message_type": "telemetry",
        "telemetry": {"temperature_c": 23.7, "humidity_percent": 51.0},
        "status": "online",
        "metadata": {"source": "development-mqtt-simulator"},
    }
    envelope = {"credential": credential, "message": message}
    info = client.publish(
        f"nexlab/devices/{int(device_id)}/telemetry",
        json.dumps(envelope),
        qos=1,
        retain=False,
    )
    info.wait_for_publish(timeout=5)
    client.disconnect()
    client.loop_stop()
    if info.rc != mqtt.MQTT_ERR_SUCCESS:
        print("MQTT simulator publish failed.", file=sys.stderr)
        return 1
    print("Published one simulated telemetry message; credential was not printed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
