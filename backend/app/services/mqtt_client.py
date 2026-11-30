"""Optional non-blocking Paho MQTT subscriber for local development."""

import asyncio
import logging
import ssl
from concurrent.futures import Future

from sqlalchemy.orm import sessionmaker

from app.services.activity import record_activity
from app.services.mqtt_ingestion import MQTTIngestionService

logger = logging.getLogger(__name__)


class MQTTClientService:
    def __init__(
        self,
        session_factory: sessionmaker,
        *,
        enabled: bool,
        host: str,
        port: int,
        username: str | None = None,
        password: str | None = None,
        client_id: str = "nexlab-backend",
        tls_enabled: bool = False,
        tls_ca_certs: str | None = None,
        client_factory=None,
    ) -> None:
        self.enabled = enabled
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.client_id = client_id
        self.tls_enabled = tls_enabled
        self.tls_ca_certs = tls_ca_certs
        self.client_factory = client_factory
        self.ingestion = MQTTIngestionService(session_factory)
        self.session_factory = session_factory
        self.state = "disabled" if not enabled else "disconnected"
        self._client = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stopping = False

    def _record_connection_event(self, event_type: str, description: str, severity: str | None = None) -> None:
        try:
            with self.session_factory() as session:
                record_activity(session, event_type, description, source="mqtt", severity=severity)
                session.commit()
        except Exception as exc:
            logger.warning("MQTT status event could not be stored (%s).", type(exc).__name__)

    def status(self) -> dict[str, str | bool | int]:
        return {
            "enabled": self.enabled,
            "connected": self.state == "connected",
            "state": self.state,
            "host": self.host if self.enabled else "",
            "port": self.port if self.enabled else 0,
            "data_source": "mqtt" if self.state == "connected" else "api_or_simulation",
        }

    async def start(self) -> None:
        if not self.enabled:
            return
        self._stopping = False
        self._loop = asyncio.get_running_loop()
        try:
            factory = self.client_factory
            if factory is None:
                import paho.mqtt.client as mqtt

                factory = lambda: mqtt.Client(
                    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                    client_id=self.client_id,
                    protocol=mqtt.MQTTv311,
                )
            client = factory()
            self._client = client
            client.on_connect = self._on_connect
            client.on_connect_fail = self._on_connect_fail
            client.on_disconnect = self._on_disconnect
            client.on_message = self._on_message
            if self.username is not None:
                client.username_pw_set(self.username, self.password or "")
            if self.tls_enabled:
                client.tls_set(ca_certs=self.tls_ca_certs, cert_reqs=ssl.CERT_REQUIRED)
            if hasattr(client, "reconnect_delay_set"):
                client.reconnect_delay_set(min_delay=1, max_delay=30)
            client.connect_async(self.host, self.port, keepalive=30)
            client.loop_start()
            self.state = "connecting"
        except Exception as exc:
            self.state = "error"
            # Exception messages may contain connection details; keep logs generic.
            logger.warning("MQTT client could not start (%s).", type(exc).__name__)

    async def stop(self) -> None:
        self._stopping = True
        client, self._client = self._client, None
        if client is not None:
            try:
                client.disconnect()
                client.loop_stop()
            except Exception as exc:
                logger.warning("MQTT client shutdown issue (%s).", type(exc).__name__)
        self.state = "disconnected" if self.enabled else "disabled"

    def _on_connect(self, client, userdata, flags, reason_code, properties=None) -> None:
        failure = getattr(reason_code, "is_failure", bool(reason_code))
        if failure:
            self.state = "error"
            self._record_connection_event("mqtt.connection_error", "MQTT broker rejected the connection.", "warning")
            logger.warning("MQTT broker connection was rejected.")
            return
        was_connected = self.state == "connected"
        self.state = "connected"
        client.subscribe("nexlab/devices/+/telemetry", qos=1)
        client.subscribe("nexlab/devices/+/status", qos=1)
        if not was_connected:
            self._record_connection_event("mqtt.connected", "MQTT broker connection established.")

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code=None, properties=None) -> None:
        was_connected = self.state == "connected"
        if self.enabled:
            self.state = "disconnected"
        if was_connected and not self._stopping:
            self._record_connection_event("mqtt.disconnected", "MQTT broker connection was lost.", "warning")

    def _on_connect_fail(self, client, userdata) -> None:
        first_failure = self.state != "error"
        self.state = "error"
        if first_failure:
            self._record_connection_event("mqtt.connection_error", "MQTT broker could not be reached.", "warning")
        logger.warning("MQTT broker connection failed; automatic reconnect remains enabled.")

    def _on_message(self, client, userdata, message) -> None:
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        future: Future = asyncio.run_coroutine_threadsafe(
            self.ingestion.handle_message(message.topic, message.payload), loop
        )
        future.add_done_callback(self._message_finished)

    @staticmethod
    def _message_finished(future: Future) -> None:
        try:
            future.result()
        except Exception as exc:
            # Never include exception text or message payload in logs.
            logger.info("MQTT message rejected (%s).", type(exc).__name__)
