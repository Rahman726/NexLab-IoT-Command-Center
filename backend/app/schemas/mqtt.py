"""MQTT-only envelope: credentials stay outside the shared telemetry contract."""

from pydantic import BaseModel, ConfigDict, SecretStr

from app.schemas.device_message import DeviceMessage


class MQTTIncomingEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    credential: SecretStr
    message: DeviceMessage
