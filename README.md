# NexLab IoT Command Center

NexLab IoT Command Center is an IoT monitoring and device management platform in development. Its goal is to give operators one place to register connected devices, observe telemetry and status, review alerts, and manage supported device actions.

## Current status

The repository contains a responsive Phase 1 frontend simulation and a Phase 2 local-development API. The frontend still uses its own simulated data; it is not connected to the backend yet. The backend uses FastAPI, SQLAlchemy, SQLite, Pydantic, and WebSockets to demonstrate projects, devices, readings, and alerts. No real hardware, MQTT broker, authentication, or production security is included.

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

### Planned future platform components

- Device messaging: MQTT, using a broker such as Eclipse Mosquitto.
- Production data storage: PostgreSQL; time-series storage options will be evaluated during design.
- Firmware: ESP32-compatible C++ using PlatformIO or the Arduino ecosystem.
- Local development: Docker Compose for supporting services when implementation begins.

## Architecture overview

~~~text
IoT devices / ESP32 firmware
          │ telemetry and status (MQTT)
          ▼
     MQTT broker
          │
          ▼
 Device MQTT path (planned) ───── PostgreSQL (future)
          │
          ▼
      Future ingestion
          │
          └────────────── Web API
                         │
                         ▼
              React dashboard (simulation)
~~~

The current backend uses SQLite locally. The MQTT path and PostgreSQL storage shown above are future architecture. Device commands will follow a controlled backend-to-broker path. Authentication, encrypted connections, input validation, and safe handling of secrets are requirements before connecting real devices.

## Current implementation boundaries

- Sample device records, sensor readings, and alerts are defined in the frontend source.
- Temperature and humidity values update locally in the browser every few seconds.
- Switches only update local UI state; they do not publish commands.
- Frontend switches and charts remain local UI simulation and do not call the backend.
- The backend stores development data in a local SQLite file and optionally seeds sample rows.
- The backend has no authentication, authorization, MQTT integration, real device connection, or production security controls.

## Development roadmap

1. Foundation and Phase 1 UI: complete the responsive frontend simulation.
2. Phase 2 backend: add local API, SQLite models, sample seed data, validation, and WebSocket reading events.
3. Frontend integration: connect dashboard views to the backend behind clear loading and error states.
4. Device integration: define MQTT contracts and add a sample firmware client and controlled command flow.
5. Hardening: add access control, production data storage, observability, and deployment-specific security before real devices are connected.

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
uvicorn app.main:app --reload
~~~

The API is at http://127.0.0.1:8000, interactive docs at http://127.0.0.1:8000/docs, and health check at http://127.0.0.1:8000/api/health. See [backend setup and API notes](backend/README.md) for configuration, endpoints, and tests. The Phase 1 frontend remains on simulated data until a separate integration phase.

### Run the dashboard and backend together

After installing the frontend dependencies and setting up the backend virtual environment, run this from the repository root:

~~~powershell
cd frontend
npm run dev:full
~~~

Open http://127.0.0.1:9000. Vite serves the dashboard there and forwards `/api` and `/ws` requests to the FastAPI service on port 8000, so the browser uses one local address. Stop both services with Ctrl+C. The dashboard itself still displays Phase 1 simulated readings until frontend API integration is implemented.

### Frontend production build

~~~bash
cd frontend
npm run build
npm run preview
~~~

Vite writes production assets to frontend/dist/.

## Vercel preparation

The frontend is ready for Vercel static-build configuration; it has not been deployed.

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
│   └── PROJECT_OVERVIEW.md
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── src/
│       ├── components/
│       └── data/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   ├── requirements.txt
│   └── README.md
└── firmware/
~~~

The frontend simulation and local-development backend are implemented. Firmware integration remains a later phase.

## Security principles

- Keep credentials and tokens out of source control and browser bundles.
- Use encrypted transport and authenticated device identities.
- Validate telemetry and command payloads.
- Apply least-privilege user and service access.
- Record security-relevant device management events.

For framework setup and Vercel build behavior, see the official [Vite guide](https://vite.dev/guide/) and [Vite on Vercel documentation](https://vercel.com/docs/frameworks/frontend/vite).
