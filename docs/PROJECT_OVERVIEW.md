# Project Overview

## Purpose

NexLab IoT Command Center is an IoT monitoring and device management platform in development. It aims to bring device inventory, connectivity, telemetry, alerts, and supported management actions into a unified operator experience.

## Phase 1 and Phase 2 scope

Phase 1 provides a responsive frontend simulation built with React, JavaScript, and Vite. It includes dashboard summaries, simulated environmental charts, sample device cards, local-only control switches, and sample alerts.

The Phase 1 frontend simulation is not connected to the backend. Phase 2 adds a local-development API and SQLite storage, but there is still no device firmware, real device, MQTT connection, authentication, or production security.

## Intended components

### Frontend (frontend/)

React/Vite web interface for device inventory, status, simulated telemetry charts, sample alerts, and local-only demo controls.

### Backend (backend/)

Implemented Phase 2 local API with FastAPI, Pydantic schemas, SQLAlchemy models, SQLite persistence, development seed data, REST endpoints for projects/devices/readings/alerts, and WebSocket broadcasts for new readings. The frontend is not connected to this API yet.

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

The MQTT and device portions remain planned. The current backend accepts local REST requests and broadcasts newly created sensor readings over WebSockets.

## Technology direction

- Frontend: React, JavaScript, Vite, Tailwind CSS, Recharts, Lucide React, and Framer Motion.
- Backend: Python, FastAPI, Pydantic, and SQLAlchemy.
- Phase 2 local storage: SQLite.
- Future device messaging: MQTT.
- Future production data storage: PostgreSQL; time-series needs remain to be evaluated.
- Firmware: ESP32-compatible C++ with PlatformIO or Arduino tooling.
- Local development: Docker Compose for future supporting services.

## Current implementation boundaries

- Sample device records, sensor readings, and alerts are defined in frontend source.
- Temperature and humidity values change locally in the browser every few seconds.
- Switches change only local UI state and do not send commands.
- The frontend remains a local simulation and is not connected to the API.
- The local API persists demo/request data in SQLite and has no authentication, MQTT broker, or hardware connection.
- The backend is a development foundation, not production-ready security.

## Backend local setup

See [backend/README.md](../backend/README.md) for Python setup, configuration, API routes, and test instructions. Start it from the `backend/` directory with `uvicorn app.main:app --reload`; the health check is `/api/health`.

## Frontend deployment preparation

The Vite app is configured for a static Vercel build. Set the Vercel project root to frontend; use npm install, npm run build, and dist as the output directory. No environment variables are needed for the simulation. This preparation does not mean the project has been deployed.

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
