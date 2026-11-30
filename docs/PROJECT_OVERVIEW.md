# Project Overview

## Purpose

NexLab IoT Command Center is an IoT monitoring and device management platform in development. It aims to bring device inventory, connectivity, telemetry, alerts, and supported management actions into a unified operator experience.

## Implemented phases

Phase 1 provides a responsive frontend foundation built with React, JavaScript, and Vite. The dashboard control switches remain local-only; the current summary cards and telemetry charts use stored API/MQTT data.

Phase 2 adds a local FastAPI/SQLite API. Phase 3 adds a project-associated universal device registry, adapter descriptors, capability/protocol choices, standardized message validation, and a responsive registry UI. Phase 3.5 adds optional authenticated MQTT telemetry ingestion, SQLite persistence, and WebSocket broadcasts. Phase 4 adds persistent activity, actual-data analytics, complete device details, and dashboard activity links. No physical hardware has been certified.

## Intended components

### Frontend (frontend/)

React/Vite web interface for API-backed dashboard summaries, telemetry, alerts, registry, Activity History, Analytics, and Device Details, with preview-only local control switches.

### Backend (backend/)

Implemented local API with FastAPI, Pydantic schemas, SQLAlchemy models, SQLite persistence, additive migrations, development seed data, project/device/reading/alert/activity/analytics routes, adapter/options catalogs, optional authenticated MQTT ingestion, and WebSocket broadcasts for stored readings.

### Adapter architecture (backend/app/adapters/)

Board-family interfaces cover ESP32, Raspberry Pi, Arduino, STM32, robotics, vehicles, and custom adapters. Protocol entries cover MQTT, HTTP/REST, WebSocket, Bluetooth Classic, BLE, and serial. The optional MQTT ingestion service is operational for registered devices with per-device credentials; other catalog entries remain `interface_only` or `simulated` and do not certify hardware compatibility.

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

The current backend accepts local REST requests, serves registry records and adapter metadata, and broadcasts saved sensor readings. When enabled, the MQTT service validates registered device identity, persists accepted telemetry, and broadcasts readings. Physical firmware and transports other than MQTT remain future work.

## Technology direction

- Frontend: React, JavaScript, Vite, Tailwind CSS, Recharts, Lucide React, and Framer Motion.
- Backend: Python, FastAPI, Pydantic, and SQLAlchemy.
- Phase 2 local storage: SQLite.
- Phase 3 device categories, protocols, and capabilities use validated domain enums and JSON fields.
- Adapter interfaces normalize a shared device-message contract.
- Optional local development device messaging: MQTT.
- Future production data storage: PostgreSQL; time-series needs remain to be evaluated.
- Firmware: ESP32-compatible C++ with PlatformIO or Arduino tooling.
- Local development: Docker Compose for future supporting services.

## Current implementation boundaries

- Development sample device records, sensor readings, and alerts are seeded by the backend when its SQLite database is empty.
- Stored temperature and humidity readings do not change in the browser; new sensor updates come from API/MQTT messages over WebSocket.
- Switches change only local UI state and do not send commands.
- Dashboard sensor charts, summaries, Activity History, Analytics, and Device Details use the local API; only explicitly labeled control switches are preview controls.
- The local API persists development seed and request data in SQLite and has no user API authentication or authorization.
- MQTT device credentials are provisioned through a local command, stored only as hashes, and never returned in device response schemas.
- Historical activity only covers events recorded since Phase 4; communication history is not reconstructed from older readings. Uptime needs observed connection transitions and is otherwise unavailable.
- Protocol and board-family catalog entries do not guarantee compatibility or create a live connection.
- The backend is a development foundation, not production-ready security.

## Phase 4 activity, analytics, and details

Activity events are append-only SQLite rows created alongside supported API/MQTT changes. `GET /api/activity` supports event type, device/project, date, and pagination filters. Old rows are not backfilled. `GET /api/analytics/overview` aggregates actual readings and observed connection transitions; missing battery data and unobserved uptime are unavailable, not zero. `GET /api/devices/{device_id}/overview` supplies latest telemetry, up to 50 filtered readings, related alerts, and connection history. See [PHASE4_ARCHITECTURE.md](PHASE4_ARCHITECTURE.md).

## Registry API

- `GET /api/devices` and `POST /api/devices`
- `GET /api/devices/{device_id}`
- `GET /api/device-options`
- `GET /api/adapters`
- Existing Phase 2 project, sensor-reading, alert, health, and WebSocket endpoints remain available.

The common `DeviceMessage` schema contains device/project IDs, timestamp, message type, telemetry, status, and metadata. The MQTT subscriber validates this message with a per-device credential; there is no REST device-ingestion endpoint.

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
