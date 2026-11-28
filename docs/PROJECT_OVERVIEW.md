# Project Overview

## Purpose

NexLab IoT Command Center is an IoT monitoring and device management platform in development. It aims to bring device inventory, connectivity, telemetry, alerts, and supported management actions into a unified operator experience.

## Implemented phases

Phase 1 provides a responsive frontend simulation built with React, JavaScript, and Vite. It includes dashboard summaries, simulated environmental charts, sample device cards, local-only control switches, and sample alerts.

Phase 2 adds a local FastAPI/SQLite API. Phase 3 adds a project-associated universal device registry, adapter descriptors, capability/protocol choices, standardized message validation, and a responsive registry UI. The dashboard's sensor charts and switches remain a simulation; no hardware or external transport is connected.

## Intended components

### Frontend (frontend/)

React/Vite web interface for simulated telemetry plus an API-backed Device Registry, Add Device form, and Device Details view.

### Backend (backend/)

Implemented local API with FastAPI, Pydantic schemas, SQLAlchemy models, SQLite persistence, an additive Phase 3 device-table migration, development seed data, project/device/reading/alert REST routes, adapter/options catalogs, and WebSocket broadcasts for sensor readings. The registry UI calls project and device endpoints; dashboard charts still use local demo data.

### Adapter architecture (backend/app/adapters/)

Board-family interfaces cover ESP32, Raspberry Pi, Arduino, STM32, robotics, vehicles, and custom adapters. Protocol entries cover MQTT, HTTP/REST, WebSocket, Bluetooth Classic, BLE, and serial. Adapters validate a common message shape; catalog entries are marked `interface_only` or `simulated`, and no external transport is started.

See [DEVICE_INTEGRATION.md](DEVICE_INTEGRATION.md) for the message contract, adapter catalog boundary, and security details.

### Firmware (firmware/)

Planned embedded client code and examples for supported boards such as ESP32. Firmware will communicate through defined, authenticated messaging contracts.

### Documentation (docs/)

Architecture notes, API and message contracts, setup guidance, and operational documentation.

## High-level future device data flow

1. A device reports telemetry and connection events to an MQTT broker.
2. Backend services validate incoming messages and associate them with registered devices.
3. Valid telemetry and events are stored for current status and historical review.
4. The frontend reads authorized data through the backend API.
5. A user action is validated by the backend before any supported device command is sent through the broker.

The current backend accepts local REST requests, serves registry records and adapter metadata, and broadcasts sensor-reading events. Device transports and firmware ingestion remain future work.

## Technology direction

- Frontend: React, JavaScript, Vite, Tailwind CSS, Recharts, Lucide React, and Framer Motion.
- Backend: Python, FastAPI, Pydantic, and SQLAlchemy.
- Phase 2 local storage: SQLite.
- Phase 3 device categories, protocols, and capabilities use validated domain enums and JSON fields.
- Adapter interfaces normalize a shared device-message contract.
- Future device messaging: MQTT.
- Future production data storage: PostgreSQL; time-series needs remain to be evaluated.
- Firmware: ESP32-compatible C++ with PlatformIO or Arduino tooling.
- Local development: Docker Compose for future supporting services.

## Current implementation boundaries

- Sample device records, sensor readings, and alerts are defined in frontend source.
- Temperature and humidity values change locally in the browser every few seconds.
- Switches change only local UI state and do not send commands.
- Dashboard sensor charts/controls remain local simulation; the device registry uses the local API.
- The local API persists demo/request data in SQLite and has no active device transport, credential provisioning, API authentication, or authorization.
- Credential primitives generate high-entropy secrets and store only hashes, but are not exposed by the API. Credentials never appear in device response schemas.
- Protocol and board-family catalog entries do not guarantee compatibility or create a live connection.
- The backend is a development foundation, not production-ready security.

## Registry API

- `GET /api/devices` and `POST /api/devices`
- `GET /api/devices/{device_id}`
- `GET /api/device-options`
- `GET /api/adapters`
- Existing Phase 2 project, sensor-reading, alert, health, and WebSocket endpoints remain available.

The common `DeviceMessage` schema contains device/project IDs, timestamp, message type, telemetry, status, and metadata. It is currently used by adapter validation interfaces; there is no authenticated device-ingestion endpoint yet.

## Backend local setup

See [backend/README.md](../backend/README.md) for Python setup, configuration, API routes, and test instructions. Start it from the `backend/` directory with `uvicorn app.main:app --reload`; the health check is `/api/health`.

## Frontend deployment preparation

The Vite app is configured for a static Vercel build. Set the Vercel project root to frontend; use npm install, npm run build, and dist as the output directory. This does not deploy the API. The local Vite proxy is development-only; deployment needs a separately hosted API and an equivalent routing/API URL configuration. This preparation does not mean the project has been deployed.

## Security principles for future implementation

- Keep credentials and tokens out of source control and browser bundles.
- Use encrypted transport and authenticated device identities.
- Validate telemetry and command payloads.
- Apply least-privilege user and service access.
- Record security-relevant device management events.

## Open design questions

- Which device families and protocols are in the first release?
- What telemetry volume and retention periods are expected?
- Which MQTT broker and hosting model fit the deployment needs?
- Which time-series storage approach is appropriate?
- What user roles and command safeguards are required?
