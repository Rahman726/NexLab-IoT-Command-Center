# NexLab IoT Command Center

NexLab IoT Command Center is an IoT monitoring and device management platform in development. Its goal is to give operators one place to register connected devices, observe telemetry and status, review alerts, and manage supported device actions.

## Current status

The repository contains the Phase 1 dashboard simulation, Phase 2 local API, and Phase 3 universal device registry. The registry UI uses the API for projects and device records; dashboard charts and controls remain simulated. Adapter catalogs and message validation are present, while hardware, MQTT, HTTP device transport, Bluetooth/BLE, and serial connections are not active.

Phase 2.5 connects dashboard device counts/status, latest sensor summaries, historical charts, registry records, and alerts to the FastAPI/SQLite API. The dashboard listens for new sensor readings on `/ws/sensors` and refreshes API snapshots periodically. Device registration is persisted through `POST /api/devices`. Control-panel switches still change local preview state only; no real hardware commands are sent. Empty API telemetry is shown as empty rather than generated sensor data.

## Project goals

- Provide a clear, centralized view of IoT device health and activity.
- Collect and present telemetry in a useful, understandable way.
- Make device organization and routine management easier.
- Build a secure foundation that can grow from prototypes to a larger fleet.
- Keep the web application, backend services, and device firmware organized as separate parts.

## Planned features

- Device registration, groups, metadata, and connection status.
- Live and historical telemetry views.
- Threshold-based alerts and an event history.
- Authenticated device commands for supported hardware.
- Firmware version visibility and a future update workflow.
- User access controls and audit-friendly activity records.

These platform features are planned; they are not connected to the Phase 1 simulation.

## Technology stack

### Phase 1 frontend

- React with JavaScript and Vite
- Tailwind CSS
- Recharts for simulated sensor charts
- Lucide React for icons
- Framer Motion for interface animations

### Phase 2 backend

- Python with FastAPI and Pydantic.
- SQLAlchemy ORM with SQLite for local development.
- WebSocket broadcast for newly submitted sensor readings.

### Phase 3 device architecture

- Universal device records associated with projects, with category, type, manufacturer/model, protocol, status, public metadata, and validated capabilities.
- Modular board and protocol adapter interfaces with a shared device-message schema.
- SQLite additive schema migration for existing Phase 2 device records.
- Per-device credential hash storage primitives; credential provisioning and authenticated ingestion are not enabled.

### Planned future platform components

- Device messaging: MQTT, using a broker such as Eclipse Mosquitto.
- Production data storage: PostgreSQL; time-series storage options will be evaluated during design.
- Firmware: ESP32-compatible C++ using PlatformIO or the Arduino ecosystem.
- Local development: Docker Compose for supporting services when implementation begins.

## Architecture overview

See [Universal Device Integration Architecture](docs/DEVICE_INTEGRATION.md) for Phase 3 registry fields, adapter modes, message shape, APIs, and credential boundaries.

~~~text
IoT devices / ESP32 firmware
          │ telemetry and status (MQTT)
          ▼
     MQTT broker
          │
          ▼
 Device transports (future)
          │
          ▼
 Adapter interfaces ──────────────┐
 (validation only in Phase 3)       │
                                   ▼
                         FastAPI registry API ── SQLite
                                   │
                 ┌─────────────────┴──────────────────┐
                 ▼                                    ▼
       React device registry              React dashboard (simulation)
~~~

The local backend uses SQLite. Device transports, broker ingestion, and PostgreSQL are future architecture. Adapter entries describe extension points and schema validation only; they do not claim hardware compatibility or create connections. No vehicle movement or flight-control commands are included.

## Current implementation boundaries

- Sample device records, sensor readings, and alerts are defined in the frontend source.
- Temperature and humidity values update locally in the browser every few seconds.
- Switches only update local UI state; they do not publish commands.
- Frontend registry reads and creates device records through the backend API; dashboard switches and charts remain local simulation.
- The backend stores development data in a local SQLite file and optionally seeds sample rows.
- Device credentials are represented by a hash-only storage model/service, but there is no credential provisioning endpoint, API authentication, authorization, MQTT integration, real device connection, or production security controls.
- Sensitive metadata keys are rejected, and validation responses omit submitted values.

## Development roadmap

1. Foundation and Phase 1 UI: complete the responsive frontend simulation.
2. Phase 2 backend: add local API, SQLite models, sample seed data, validation, and WebSocket reading events.
3. Universal device architecture: registry pages, extensible adapter interfaces, standard messages, and capability metadata.
4. Frontend integration: connect telemetry views to authorized backend data behind clear loading and error states.
5. Device integration: define transport security and contracts before implementing specific hardware links.
6. Hardening: add access control, production data storage, observability, and deployment-specific security before real devices are connected.

## Installation and local development

### Prerequisites

- Node.js 20.19+ or 22.12+ (Node.js 24 is also suitable)
- npm
- Python 3.10+ and pip to run the backend

### Run the frontend

From the repository root:

~~~bash
cd frontend
npm install
npm run dev
~~~

Open the local URL printed by Vite in your browser.

### Run the backend API

In a second terminal, from the repository root:

~~~powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
~~~

The API is at http://127.0.0.1:8001, interactive docs at http://127.0.0.1:8001/docs, and health check at http://127.0.0.1:8001/api/health. See [backend setup and API notes](backend/README.md) for configuration, endpoints, and tests. The dashboard telemetry remains simulated while registry data uses the API.

### Run the dashboard and backend together

After installing the frontend dependencies and setting up the backend virtual environment, run this from the repository root:

~~~powershell
cd frontend
npm run dev:full
~~~

Open http://127.0.0.1:9000. Vite serves the dashboard there and forwards `/api` and `/ws` requests to the FastAPI service on port 8001, so the browser uses one local address. Stop both services with Ctrl+C. Dashboard charts and controls remain simulated.

### Frontend production build

~~~bash
cd frontend
npm run build
npm run preview
~~~

Vite writes production assets to frontend/dist/.

## Vercel preparation

The frontend is ready for Vercel static-build configuration; it has not been deployed. The Vite `/api` and `/ws` proxies only apply during local development. A deployed registry needs a separately hosted API and an equivalent production proxy or API base URL.

When importing the repository into Vercel, use:

- Root Directory: frontend
- Framework Preset: Vite
- Install Command: npm install
- Build Command: npm run build
- Output Directory: dist
- Environment variables: none are required for Phase 1

Vercel can detect the Vite build from the frontend package. No vercel.json is needed for this setup. Backend, database, MQTT, and device credentials are not part of this frontend deployment.

## Repository layout

~~~text
NexLab-IoT-Command-Center/
├── README.md
├── .gitignore
├── LICENSE
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   └── DEVICE_INTEGRATION.md
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   ├── scripts/
│   └── src/
│       ├── components/
│       ├── data/
│       └── lib/
├── backend/
│   ├── app/
│   │   ├── adapters/
│   │   ├── api/
│   │   ├── domain/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   ├── requirements.txt
│   └── README.md
└── firmware/
~~~

The dashboard simulation, project/device registry, and local-development API are implemented. Physical transport and firmware integration remain later phases.

## Security principles

- Keep credentials and tokens out of source control and browser bundles.
- Use encrypted transport and authenticated device identities.
- Validate telemetry and command payloads.
- Apply least-privilege user and service access.
- Record security-relevant device management events.

For framework setup and Vercel build behavior, see the official [Vite guide](https://vite.dev/guide/) and [Vite on Vercel documentation](https://vercel.com/docs/frameworks/frontend/vite).
