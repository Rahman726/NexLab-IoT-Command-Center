# Universal Device Integration Architecture

## Phase 3 scope

Phase 3 introduces a project-associated device registry, adapter extension points, capability/protocol metadata, and a shared message schema. It does not connect physical hardware or external transports.

```text
Project → Device registry → Adapter interface → Standard message schema
                                  │
                                  └─ interface-only or simulated validation
```

The registry is usable now for recording device descriptions and linking each record to a project. Dashboard telemetry and controls remain Phase 1 simulation data.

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

Message types include telemetry, status, heartbeat, and event. Unknown top-level fields are rejected. Metadata containing credential-like keys is rejected. Phase 3 validates this schema through adapter interfaces; it does not add an authenticated device-ingestion endpoint.

## Registry APIs

- `GET /api/devices` (optional `project_id` filter), `POST /api/devices`
- `GET /api/devices/{device_id}` including a small project summary
- `GET /api/device-options` for categories, protocols, statuses, and capabilities
- `GET /api/adapters` for adapter descriptors
- Phase 2 project, sensor-reading, alert, health, and WebSocket routes remain.

The frontend Device Registry uses these APIs for listing, registration, and detail views. Device details include the latest 50 stored readings from `GET /api/sensors/readings?device_id={id}`. Vite proxies `/api` and `/ws` during local development; production hosting needs its own API routing configuration.

## Credential boundary

`DeviceCredential` stores a SHA-256 digest and a short lookup prefix, never the raw credential. `issue_credential_material()` creates a high-entropy secret in memory; `verify_credential()` uses constant-time digest comparison. There is no credential provisioning endpoint or request-authentication middleware in this phase, because the API has no user authentication/authorization. This primitive is not a production security system and should not be connected to real devices yet.
