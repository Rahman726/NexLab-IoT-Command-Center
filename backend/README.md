# NexLab IoT Command Center API

Phase 2 API, Phase 3 universal device registry, Phase 3.5 optional MQTT telemetry subscriber, and Phase 4 activity/analytics APIs built with FastAPI, SQLAlchemy, SQLite, Pydantic, WebSockets, and Paho MQTT.

## Requirements

- Python 3.10 or newer
- pip
- Docker Desktop with Compose, only if using the bundled local Mosquitto broker

## Setup (Windows PowerShell)

From the repository root:

~~~powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
~~~

The standalone API listens at http://127.0.0.1:8001. Interactive API documentation is at /docs.

To run the dashboard and backend together using the existing startup process, run `node scripts/dev-full.js` from `frontend/`. Open http://127.0.0.1:5174; Vite proxies `/api` and `/ws` to the API on port 8003.

## Endpoints

- GET /api/health
- GET, POST /api/projects
- GET, POST, PATCH /api/devices
- GET /api/devices/{device_id}
- GET /api/devices/{device_id}/overview
- GET /api/device-options
- GET /api/adapters
- GET, POST /api/sensors/readings
- GET, POST /api/alerts; PATCH /api/alerts/{alert_id}
- GET /api/activity
- GET /api/analytics/overview
- WebSocket /ws/sensors
- GET /api/mqtt/status

New sensor readings sent to the REST endpoint are broadcast to connected WebSocket clients as a sensor_reading.created event.

## Phase 4 activity and analytics

`GET /api/activity` returns persistent, newest-first SQLite activity with `event_type`, `device_id`, `project_id`, `start`, `end`, `limit` (1–200), and `offset` filters. Events are appended for supported device/project changes, alert creation/status changes, telemetry ingestion, and MQTT/device connection transitions. Existing records are not backfilled with synthetic events; commands are not implemented.

`GET /api/analytics/overview` uses actual sensor readings and recorded activity transitions. It accepts a date range, optional device/project IDs, and a bounded reading limit. Missing battery readings and unobserved uptime are represented as unavailable. The response's `truncated` flag indicates when the returned sensor series does not include every row in the filtered period.

`GET /api/devices/{device_id}/overview` combines the device/project record, adapter status, latest available telemetry, up to 50 date-filtered readings, related alerts, and connection history. Readings retain their `api` or `mqtt` source. Credentials are not included.

Phase 4 adds the `activity_events` table and query indexes using additive startup migration/table creation. See [Phase 4 architecture](../docs/PHASE4_ARCHITECTURE.md) for response semantics and limitations.

## Universal device registry

See [the Phase 3 architecture guide](../docs/DEVICE_INTEGRATION.md) for the adapter/message contract and security boundaries.

`POST /api/devices` accepts an optional project association and validated `name`, `device_type`, `category`, `manufacturer`, `model`, `connection_protocol`, `status`, `metadata`, `capabilities`, and `location`. `GET /api/devices` supports the existing `project_id` filter; `GET /api/devices/{device_id}` includes a small project summary. Device responses never include credential hashes or raw secrets.

Categories: `esp32`, `raspberry_pi`, `arduino`, `stm32`, `robotics`, `vehicle`, `custom`.

Protocols: `mqtt`, `http_rest`, `websocket`, `bluetooth_classic`, `ble`, `serial`, `custom`.

Capabilities: `temperature_sensor`, `humidity_sensor`, `distance_sensor`, `camera`, `motor_controller`, `relay_controller`, `gps`, `battery_monitor`.

The shared `DeviceMessage` schema contains `device_id`, `project_id`, `timestamp`, `message_type`, `telemetry`, `status`, and `metadata`. The optional Paho subscriber implements the MQTT transport and validates the same schema. Board adapter catalog entries remain descriptive interfaces; receiving MQTT does not certify compatibility with ESP32 or any other hardware. There are no vehicle/flight control commands.

## Device credential boundary

The `device_credentials` table stores a one-way hash and a short lookup prefix. Provision with `python scripts/provision_mqtt_credential.py --device-id <id>` from `backend/`; the raw token is shown once in that local terminal and must be stored securely by the operator. It is never stored, logged by the app, or included in API responses. Messages carry the credential in a separate envelope and are checked with constant-time hash comparison. The local API still has no user login/authorization, so this is a development design, not production-ready security. Use TLS and a secured broker outside loopback; the bundled anonymous broker is simulation-only.

Sensitive-looking keys such as tokens, passwords, API keys, and private keys are rejected recursively inside public metadata. Validation error responses omit submitted input values to avoid echoing credentials.

## Existing database migration

On startup, existing SQLite tables receive additive columns for the Phase 3 registry, per-device credential purpose, and sensor reading source (`api` by default); Phase 4 creates its missing activity table and query indexes. Existing device, project, alert, telemetry, and credential rows are retained.

## Development data and configuration

On startup, the API creates tables and adds a small demo project, devices, readings, and alerts if the database has no projects. The SQLite file is created at backend/data/nexlab.db.

Optional environment variables:

- DATABASE_URL: SQLAlchemy database URL; defaults to the local SQLite file.
- CORS_ORIGINS: comma-separated allowed browser origins. Defaults include Vite ports 5173, 4173, and 9000 on localhost and 127.0.0.1.
- SEED_DEMO_DATA: set to false to disable sample data.
- MQTT_ENABLED: set to true to start the optional subscriber; default false.
- MQTT_BROKER_HOST / MQTT_BROKER_PORT: broker address; defaults `127.0.0.1:1883`.
- MQTT_USERNAME / MQTT_PASSWORD: optional broker login; loaded from environment only.
- MQTT_CLIENT_ID: subscriber client ID; default `nexlab-backend`.
- MQTT_TLS_ENABLED / MQTT_TLS_CA_CERTS: enable certificate-verified TLS and optionally provide a CA bundle path.

See [MQTT development instructions](../docs/MQTT_DEVELOPMENT.md) for Mosquitto, topics, simulator, credential setup, and environment variables. These defaults are for local development. No real device hardware, MQTT commands, vehicle controls, or production security are included.

If more than one backend subscriber uses the same broker at once, assign each a distinct `MQTT_CLIENT_ID`; an MQTT broker disconnects the older connection when another client presents the same ID.

## Tests

From the backend directory, with its virtual environment active:

~~~powershell
python -m pytest
~~~
