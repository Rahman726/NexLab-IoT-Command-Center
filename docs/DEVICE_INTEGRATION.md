# Universal Device Integration Architecture

## Phase 3 scope

Phase 3 introduces a project-associated device registry, adapter extension points, capability/protocol metadata, and a shared message schema. Phase 3.5 adds an optional MQTT subscriber for authenticated telemetry from registered device records. No physical hardware has been tested or certified.

```text
Device → MQTT broker → Per-device credential check → Standard message validation
                                                     ├─ SQLite sensor history
                                                     └─ Existing /ws/sensors broadcast
```

The registry stores device descriptions and project associations. Dashboard summaries, charts, alerts, and details read SQLite-backed API/MQTT data; the local control switches remain preview-only. Activity and advanced analytics behavior is documented in [Phase 4 architecture](PHASE4_ARCHITECTURE.md).

## Device record

`Device` retains its Phase 2 fields and adds:

- `category`: ESP32, Raspberry Pi, Arduino, STM32, robotics, vehicle, or custom.
- `manufacturer`, `model`, `connection_protocol`, and expanded `status`.
- `metadata`: public JSON metadata. Credential-like keys (password, token, API key, secret, private key) are rejected on input and redacted from legacy records on output.
- `capabilities`: a validated list of temperature/humidity/distance sensors, camera, motor/relay controller, GPS, battery monitor, and `other_sensor` for additional compatible sensor types.
- Existing `project_id` links the device to a project; it can be unassigned while being drafted.

The SQLite startup migration only adds columns. It leaves current records in place and assigns neutral `custom`/`custom` defaults when the original row did not specify a category or protocol; it does not infer hardware.

## Adapter interfaces

`backend/app/adapters/DeviceAdapter` defines `normalize_message()`. It does not define a connection, command, or transport-opening method. Board-family adapters cover ESP32, Raspberry Pi, Arduino, STM32, robotics, vehicles, and custom projects. Transport catalog entries cover MQTT, HTTP/REST, WebSocket, Bluetooth Classic, BLE, and serial.

`GET /api/adapters` returns descriptors with a `mode`:

- `interface_only`: a place for a future transport-specific implementation; no connection code is active.
- `simulated`: validates a message shape locally; it does not connect to a broker or device.

Adapter descriptors are not a compatibility certification. No vehicle movement, flight control, or other hardware commands are offered.

## Standard message shape

The Pydantic `DeviceMessage` schema is the common adapter boundary:

```json
{
  "device_id": 12,
  "project_id": 4,
  "timestamp": "2026-11-28T12:00:00Z",
  "message_type": "telemetry",
  "telemetry": {"temperature_c": 22.4},
  "status": "online",
  "metadata": {"source": "local-simulation"}
}
```

Message types include telemetry, status, heartbeat, and event. Unknown fields are rejected. MQTT wraps the standard message in `{ "credential": "<device token>", "message": { ...DeviceMessage } }`; the credential is excluded from the DeviceMessage schema and is never written to the database or application logs. The local one-time provisioning command stores only its SHA-256 hash.

## Phase 3.5 MQTT transport

The optional Paho client starts in FastAPI lifespan without blocking application startup. It reconnects with bounded backoff, subscribes at QoS 1, and closes its network loop during shutdown. It listens only to telemetry and status topics. Message size is limited, topic device IDs must match the payload, device/project association must match the registry, and a live per-device credential is required.

```text
nexlab/devices/{device_id}/telemetry
nexlab/devices/{device_id}/status
```

Telemetry supports numeric values like `temperature_c: 22.4` and explicit `{ "value": 22.4, "unit": "°C" }` records. Valid measurements become `SensorReading` rows marked `source=mqtt`; existing REST-submitted rows default to `source=api`. After commit, each reading is broadcast in the existing `sensor_reading.created` WebSocket event shape. Status and heartbeat messages update registered device status; no command topics are subscribed to.

`GET /api/mqtt/status` returns connection state only and omits broker credentials. The dashboard displays MQTT connection state in its header, chart source labels, and device telemetry history source badges.

See [MQTT local development guide](MQTT_DEVELOPMENT.md) for Mosquitto setup and simulated publishing. The bundled broker is anonymous and loopback-bound for development only. Use broker authentication and certificate-verified TLS before connecting over a network. The FastAPI app still lacks user authentication/authorization and is not production ready.

## Registry APIs

- `GET /api/devices` (optional `project_id` filter), `POST /api/devices`
- `GET /api/devices/{device_id}` including a small project summary
- `GET /api/device-options` for categories, protocols, statuses, and capabilities
- `GET /api/adapters` for adapter descriptors
- Phase 2 project, sensor-reading, alert, health, and WebSocket routes remain.

The frontend Device Registry uses these APIs for listing, registration, and detail views. `GET /api/devices/{device_id}/overview` returns the latest sensor values, up to 50 filtered readings, related alerts, and recorded connection history. Vite proxies `/api` and `/ws` during local development; production hosting needs its own API routing configuration.

## Credential boundary

`DeviceCredential` stores a SHA-256 digest and a short lookup prefix, never the raw credential. `issue_credential_material()` creates a high-entropy secret in memory; `verify_credential()` uses constant-time digest comparison. There is no credential provisioning endpoint or request-authentication middleware in this phase, because the API has no user authentication/authorization. This primitive is not a production security system and should not be connected to real devices yet.
