"""Validate authenticated MQTT telemetry and persist it using existing models."""

import json
import math
import re
from datetime import timezone

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.domain.device import DeviceMessageType, DeviceStatus
from app.models import Device, DeviceCredential, SensorReading
from app.schemas.mqtt import MQTTIncomingEnvelope
from app.schemas.sensor_reading import SensorReadingRead
from app.services.activity import record_activity
from app.services.device_credentials import verify_credential
from app.services.websocket_manager import sensor_connections

_TOPIC = re.compile(r"^nexlab/devices/(?P<device_id>[1-9][0-9]*)/(?P<kind>telemetry|status)$")
_UNIT_SUFFIXES = {
    "_c": "°C",
    "_f": "°F",
    "_percent": "%",
    "_pct": "%",
    "_m": "m",
    "_cm": "cm",
    "_v": "V",
}
_BASE_UNITS = {
    "temperature": "°C",
    "humidity": "%",
    "distance": "m",
    "battery": "%",
}


class MQTTMessageRejected(ValueError):
    """A generic rejection that deliberately contains no submitted values."""


def _metric_readings(telemetry: dict, device_id: int, recorded_at) -> list[SensorReading]:
    readings = []
    for raw_name, raw_value in telemetry.items():
        sensor_type = raw_name.strip().lower()
        unit = None
        value = raw_value
        if isinstance(raw_value, dict):
            if set(raw_value) != {"value", "unit"}:
                raise MQTTMessageRejected("Invalid telemetry metric.")
            value = raw_value["value"]
            unit = raw_value["unit"]
        elif isinstance(raw_value, (int, float)) and not isinstance(raw_value, bool):
            for suffix, resolved_unit in _UNIT_SUFFIXES.items():
                if sensor_type.endswith(suffix):
                    sensor_type = sensor_type[: -len(suffix)]
                    unit = resolved_unit
                    break
            unit = unit or _BASE_UNITS.get(sensor_type)
        else:
            raise MQTTMessageRejected("Invalid telemetry metric.")

        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(float(value))
            or not re.fullmatch(r"[a-z][a-z0-9_]{0,49}", sensor_type)
            or not isinstance(unit, str)
            or not unit.strip()
            or len(unit) > 16
        ):
            raise MQTTMessageRejected("Invalid telemetry metric.")
        readings.append(
            SensorReading(
                device_id=device_id,
                sensor_type=sensor_type,
                value=float(value),
                unit=unit.strip(),
                recorded_at=recorded_at,
                source="mqtt",
            )
        )
    if not readings:
        raise MQTTMessageRejected("Telemetry message contains no sensor readings.")
    return readings


class MQTTIngestionService:
    def __init__(self, session_factory: sessionmaker) -> None:
        self.session_factory = session_factory

    async def handle_message(self, topic: str, payload: bytes) -> bool:
        if len(payload) > 65_536:
            raise MQTTMessageRejected("MQTT message is too large.")
        match = _TOPIC.fullmatch(topic)
        if match is None:
            raise MQTTMessageRejected("Unsupported MQTT topic.")
        try:
            decoded = json.loads(payload.decode("utf-8"))
            envelope = MQTTIncomingEnvelope.model_validate(decoded)
        except (UnicodeDecodeError, json.JSONDecodeError, ValidationError, TypeError):
            raise MQTTMessageRejected("Malformed MQTT message.") from None

        topic_device_id = int(match.group("device_id"))
        message = envelope.message
        topic_kind = match.group("kind")
        if message.device_id != topic_device_id:
            raise MQTTMessageRejected("Message identity does not match its topic.")
        expected_type = DeviceMessageType.TELEMETRY if topic_kind == "telemetry" else None
        if expected_type and message.message_type != expected_type:
            raise MQTTMessageRejected("Message type does not match its topic.")
        if topic_kind == "status" and message.message_type not in {
            DeviceMessageType.STATUS,
            DeviceMessageType.HEARTBEAT,
        }:
            raise MQTTMessageRejected("Message type does not match its topic.")

        timestamp = message.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        readings = (
            _metric_readings(message.telemetry, topic_device_id, timestamp)
            if message.message_type == DeviceMessageType.TELEMETRY
            else []
        )

        with self.session_factory() as session:
            device = session.get(Device, topic_device_id)
            if device is None:
                raise MQTTMessageRejected("Device is not registered.")
            if message.project_id != device.project_id:
                raise MQTTMessageRejected("Project association does not match.")
            old_status = device.status
            credentials = session.scalars(
                select(DeviceCredential).where(
                    DeviceCredential.device_id == topic_device_id,
                    DeviceCredential.purpose == "mqtt_ingest",
                    DeviceCredential.revoked_at.is_(None),
                )
            ).all()
            if not any(
                verify_credential(envelope.credential.get_secret_value(), item.credential_hash)
                for item in credentials
            ):
                raise MQTTMessageRejected("Device authentication failed.")

            session.add_all(readings)
            device.last_seen_at = timestamp
            if message.status is not None:
                device.status = message.status.value
            elif message.message_type in {DeviceMessageType.HEARTBEAT, DeviceMessageType.TELEMETRY}:
                device.status = DeviceStatus.ONLINE.value
            if old_status != device.status and device.status in {DeviceStatus.ONLINE.value, DeviceStatus.OFFLINE.value}:
                connected = device.status == DeviceStatus.ONLINE.value
                record_activity(
                    session,
                    "device.connected" if connected else "device.disconnected",
                    f"Device {device.name} reported {'connected' if connected else 'disconnected'} status.",
                    device_id=device.id,
                    project_id=device.project_id,
                    source="mqtt",
                    severity=None if connected else "warning",
                    created_at=timestamp,
                )
            if readings:
                sensors = ", ".join(sorted({reading.sensor_type for reading in readings}))
                record_activity(
                    session, "telemetry.received", f"{sensors} telemetry received for {device.name}.",
                    device_id=device.id, project_id=device.project_id, source="mqtt", created_at=timestamp,
                )
            session.commit()
            for reading in readings:
                session.refresh(reading)
                response = SensorReadingRead.model_validate(reading)
                await sensor_connections.broadcast(
                    {"type": "sensor_reading.created", "data": response.model_dump(mode="json")}
                )
        return True
