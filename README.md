# NexLab IoT Command Center

NexLab IoT Command Center is an IoT monitoring and device management platform in development. Its goal is to give operators one place to register connected devices, observe telemetry and status, review alerts, and manage supported device actions.

## Current status

The repository contains the Phase 1 dashboard, Phase 2 local API, Phase 3 universal device registry, Phase 2.5 API integration, Phase 3.5 optional MQTT ingestion, and Phase 4 activity history, analytics, and complete device details. MQTT connects to a broker only when enabled through environment variables. No physical hardware is required for development.

Phase 2.5 connects dashboard device counts/status, latest sensor summaries, historical charts, registry records, and alerts to the FastAPI/SQLite API. The dashboard listens for new sensor readings on `/ws/sensors` and refreshes API snapshots periodically. Device registration is persisted through `POST /api/devices`. Phase 3.5 can ingest authenticated MQTT telemetry into SQLite; API and MQTT readings are labeled by source. Control-panel switches still change local preview state only; no hardware commands are sent. Empty API telemetry is shown as empty rather than generated sensor data.

The management API also supports partial device and project updates, alert status changes, and reversible device archiving. Archived devices are excluded from the active registry by default; their device record, credentials, alerts, and telemetry remain stored and can be restored. MQTT telemetry updates the device's last-seen timestamp and marks telemetry-reporting devices online. The dashboard shows online/offline/unknown device counts, unresolved alerts, API availability, and recent recorded events. Activity history is append-only SQLite data; the app does not fabricate events for earlier records. Advanced analytics uses stored readings and recorded connection transitions. Uptime is unavailable where no observed connection interval exists.

## Project goals

- Provide a clear, centralized view of IoT device health and activity.
- Collect and present telemetry in a useful, understandable way.
- Make device organization and routine management easier.
- Build a secure foundation that can grow from prototypes to a larger fleet.
- Keep the web application, backend services, and device firmware organized as separate parts.

## Planned features

- Device registration, groups, metadata, and connection status.
- Persistent device editing, reversible archiving, search, and project filtering.
- Project descriptions and membership management through the API.
- Alert acknowledgement and resolution through the API.
- Live and historical telemetry views.
- Automatic threshold-based alert rules (planned; alerts are currently stored through the API).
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

### Phase 3 and 3.5 device architecture

- Universal device records associated with projects, with category, type, manufacturer/model, protocol, status, public metadata, and validated capabilities.
- Modular board and protocol adapter interfaces with a shared device-message schema.
- SQLite additive schema migration for existing Phase 2 device records.
- Per-device MQTT credentials are generated locally and only their hashes are stored.
- Optional Paho MQTT subscriber validates registered device identity and shared message schema, persists readings in SQLite, then uses the existing WebSocket fanout.

### Future platform components

- Production data storage: PostgreSQL; time-series storage options will be evaluated during design.
- Firmware: ESP32-compatible C++ using PlatformIO or the Arduino ecosystem.
- Local development: Docker Compose for supporting services when implementation begins.

## Architecture overview

See [Universal Device Integration Architecture](docs/DEVICE_INTEGRATION.md) for registry fields, adapter modes, message shape, MQTT boundaries, and credential handling. See [Phase 4 architecture](docs/PHASE4_ARCHITECTURE.md) for event recording, analytics definitions, and API filters.

~~~text
Registered device / MQTT simulator
          │ authenticated telemetry
          ▼
     MQTT broker (optional)
          │
          ▼
 FastAPI validation and ingestion ── SQLite
          │ telemetry + activity       │
          ├──────── WebSocket ──────────┤
          ▼                             ▼
React device registry, details,   Analytics and Activity
dashboard, alerts                 History
~~~

The local backend uses SQLite. MQTT ingestion is implemented as an optional local development transport. Other device transports and PostgreSQL remain future work. Adapter entries do not certify hardware compatibility. No vehicle movement or flight-control commands are included.

## Current implementation boundaries

- Sample device records, sensor readings, and alerts are defined in the frontend source.
- Stored temperature and humidity charts update from backend readings; MQTT/API readings can arrive live over WebSocket.
- Switches only update local UI state; they do not publish commands.
- Frontend registry reads and creates device records through the backend API; dashboard charts read stored API/MQTT telemetry and switches remain local preview controls.
- The backend stores development data in a local SQLite file and optionally seeds sample rows.
- MQTT device credentials are provisioned with a local command, stored as hashes, and checked before messages are accepted. The local development API still has no user authentication/authorization and is not production-secure.
- MQTT message source is stored as `mqtt`; readings submitted through the existing REST API are marked `api`. The interface shows broker connection state and each reading's source.
- Activity events are created for supported API and MQTT lifecycle changes from the Phase 4 rollout onward. Earlier records are not backfilled with invented events.
- Analytics is derived from SQLite sensor readings. Battery appears only if such readings exist. Uptime is computed only across recorded connection transitions; otherwise it is shown as unavailable, not zero.
- Device Details shows the latest 50 filtered readings, latest sensor values, connection history, and related alerts. Battery or signal strength appears only when actual stored telemetry provides it.
- Device commands are not implemented, so command-request/completion activity is not generated.
- Sensitive metadata keys are rejected, and validation responses omit submitted values.

## Development roadmap

1. Foundation through Phase 4: responsive UI, SQLite API, universal registry, MQTT ingestion, live telemetry, activity history, analytics, and complete device details.
2. Hardening: add access control, production data storage, observability, TLS-backed broker setup, and deployment-specific security before real devices are connected.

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

### Run the dashboard and backend together (existing startup command)

After installing the frontend dependencies and setting up the backend virtual environment, run this from the repository root:

~~~powershell
cd frontend
node scripts/dev-full.js
~~~

Open http://127.0.0.1:5174. Vite forwards `/api` and `/ws` to FastAPI on port 8003. Stop both services with Ctrl+C. Dashboard control switches remain preview-only.

### Optional MQTT / Eclipse Mosquitto development setup

Install the backend dependency in the existing virtual environment, then start the local-only broker from the repository root:

~~~powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..
docker compose -f docker-compose.mqtt.yml up -d
~~~

This sample Mosquitto listener is intentionally anonymous and bound to `127.0.0.1` for local simulation only. Do not connect real devices or expose it to a network. For a shared broker, configure broker accounts and TLS first.

In the PowerShell window where the existing startup command will run, configure the backend MQTT client (broker username/password are optional for the local sample):

~~~powershell
$env:MQTT_ENABLED = "true"
$env:MQTT_BROKER_HOST = "127.0.0.1"
$env:MQTT_BROKER_PORT = "1883"
$env:MQTT_USERNAME = ""
$env:MQTT_PASSWORD = ""
$env:MQTT_TLS_ENABLED = "false"
cd frontend
node scripts/dev-full.js
~~~

The backend starts without waiting for Mosquitto. Its MQTT state appears in the dashboard top bar and at `/api/mqtt/status`. Set `MQTT_TLS_ENABLED=true` and `MQTT_TLS_CA_CERTS` for a broker with a trusted TLS certificate. See [MQTT development guide](docs/MQTT_DEVELOPMENT.md) for device credentials and the publisher simulation.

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

## Phase 4 API additions

- `GET /api/activity`: newest-first event history with event type, device, project, date, and pagination filters.
- `GET /api/analytics/overview`: stored sensor aggregates and series, telemetry volume, recorded communication events, current registry status counts, and uptime from observed connection transitions.
- `GET /api/devices/{device_id}/overview`: device/project and adapter information, latest sensor values, at most 50 date-filtered readings, related alerts, and connection history.
- `POST /api/alerts`: creates a validated alert and records its generated event. Status changes use `PATCH /api/alerts/{alert_id}`.

Phase 4 adds the `activity_events` table and indexed event queries. Startup uses additive SQLite operations and table creation; it does not clear or rewrite existing device, project, alert, or reading rows. See [Phase 4 architecture](docs/PHASE4_ARCHITECTURE.md) for event coverage and metric semantics.

## Repository layout

~~~text
NexLab-IoT-Command-Center/
├── README.md
├── .gitignore
├── LICENSE
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── DEVICE_INTEGRATION.md
│   └── PHASE4_ARCHITECTURE.md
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

### Current management endpoints

- `PATCH /api/devices/{device_id}` updates supplied device fields.
- `DELETE /api/devices/{device_id}` archives the device without deleting stored history.
- `POST /api/devices/{device_id}/restore` reactivates an archived device.
- `PATCH /api/projects/{project_id}` updates project details; `DELETE` removes the project and leaves its devices unassigned.
- `PATCH /api/alerts/{alert_id}` accepts `open`, `acknowledged`, or `resolved` status.
- `GET /api/devices?include_archived=true` includes archived records.

## Security principles

- Keep credentials and tokens out of source control and browser bundles.
- Use encrypted transport and authenticated device identities.
- Validate telemetry and command payloads.
- Apply least-privilege user and service access.
- Record security-relevant device management events.

For framework setup and Vercel build behavior, see the official [Vite guide](https://vite.dev/guide/) and [Vite on Vercel documentation](https://vercel.com/docs/frameworks/frontend/vite).
