# NexLab IoT Command Center API

Phase 2 API and Phase 3 universal device registry built with FastAPI, SQLAlchemy, SQLite, Pydantic, and WebSockets.

## Requirements

- Python 3.10 or newer
- pip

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

The API listens at http://127.0.0.1:8001. Interactive API documentation is at /docs.

To run the dashboard and backend together under one browser address, install the frontend dependencies, then run `npm run dev:full` from `frontend/`. Open http://127.0.0.1:9000; Vite proxies `/api` and `/ws` to this API service on port 8001.

## Endpoints

- GET /api/health
- GET, POST /api/projects
- GET, POST /api/devices
- GET /api/devices/{device_id}
- GET /api/device-options
- GET /api/adapters
- GET, POST /api/sensors/readings
- GET /api/alerts
- WebSocket /ws/sensors

New sensor readings sent to the REST endpoint are broadcast to connected WebSocket clients as a sensor_reading.created event.

## Universal device registry

See [the Phase 3 architecture guide](../docs/DEVICE_INTEGRATION.md) for the adapter/message contract and security boundaries.

`POST /api/devices` accepts an optional project association and validated `name`, `device_type`, `category`, `manufacturer`, `model`, `connection_protocol`, `status`, `metadata`, `capabilities`, and `location`. `GET /api/devices` supports the existing `project_id` filter; `GET /api/devices/{device_id}` includes a small project summary. Device responses never include credential hashes or raw secrets.

Categories: `esp32`, `raspberry_pi`, `arduino`, `stm32`, `robotics`, `vehicle`, `custom`.

Protocols: `mqtt`, `http_rest`, `websocket`, `bluetooth_classic`, `ble`, `serial`, `custom`.

Capabilities: `temperature_sensor`, `humidity_sensor`, `distance_sensor`, `camera`, `motor_controller`, `relay_controller`, `gps`, `battery_monitor`.

The shared `DeviceMessage` schema contains `device_id`, `project_id`, `timestamp`, `message_type`, `telemetry`, `status`, and `metadata`. Adapter classes validate this shape and provide extension points. ESP32, Raspberry Pi, Arduino, STM32, robotics, vehicle, custom, MQTT, HTTP, WebSocket, Bluetooth/BLE, and serial catalog entries are interface-only or simulated; none opens a device connection, broker, radio, or serial port. There are no vehicle/flight control commands.

## Device credential boundary

The `device_credentials` table stores a one-way hash and a short lookup prefix. `issue_credential_material` creates a high-entropy secret in memory and returns its hash for storage; `verify_credential` compares hashes in constant time. The raw value is not stored, logged, or included in API schemas. Credential issuance, request authentication, and device-ingestion routes are not enabled because the API has no user authentication or authorization yet. Do not use this local development API with real devices.

Sensitive-looking keys such as tokens, passwords, API keys, and private keys are rejected recursively inside public metadata. Validation error responses omit submitted input values to avoid echoing credentials.

## Existing database migration

On startup, SQLite databases with the Phase 2 `devices` table receive additive columns for category, manufacturer, model, protocol, metadata, and capabilities. Existing records are retained and receive neutral `custom` category/protocol defaults; the migration does not infer hardware compatibility.

## Development data and configuration

On startup, the API creates tables and adds a small demo project, devices, readings, and alerts if the database has no projects. The SQLite file is created at backend/data/nexlab.db.

Optional environment variables:

- DATABASE_URL: SQLAlchemy database URL; defaults to the local SQLite file.
- CORS_ORIGINS: comma-separated allowed browser origins. Defaults include Vite ports 5173, 4173, and 9000 on localhost and 127.0.0.1.
- SEED_DEMO_DATA: set to false to disable sample data.

These defaults are for local development. Adapter catalogs do not implement transport. The API does not provide user authentication, authorization, credential provisioning, production security, MQTT, Bluetooth, BLE, serial, or real hardware connections.

## Tests

From the backend directory, with its virtual environment active:

~~~powershell
python -m pytest
~~~
