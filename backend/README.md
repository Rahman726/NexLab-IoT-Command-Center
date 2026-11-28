# NexLab IoT Command Center API

Phase 2 local-development backend built with FastAPI, SQLAlchemy, SQLite, Pydantic, and WebSockets.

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
uvicorn app.main:app --reload
~~~

The API listens at http://127.0.0.1:8000. Interactive API documentation is at /docs.

To run the dashboard and backend together under one browser address, install the frontend dependencies, then run `npm run dev:full` from `frontend/`. Open http://127.0.0.1:9000; Vite proxies `/api` and `/ws` to this API service.

## Endpoints

- GET /api/health
- GET, POST /api/projects
- GET, POST /api/devices
- GET, POST /api/sensors/readings
- GET /api/alerts
- WebSocket /ws/sensors

New sensor readings sent to the REST endpoint are broadcast to connected WebSocket clients as a sensor_reading.created event.

## Development data and configuration

On startup, the API creates tables and adds a small demo project, devices, readings, and alerts if the database has no projects. The SQLite file is created at backend/data/nexlab.db.

Optional environment variables:

- DATABASE_URL: SQLAlchemy database URL; defaults to the local SQLite file.
- CORS_ORIGINS: comma-separated allowed browser origins. Defaults include Vite ports 5173 and 4173 on localhost and 127.0.0.1.
- SEED_DEMO_DATA: set to false to disable sample data.

These defaults are for local development. The API does not provide authentication or production security and does not connect to MQTT or hardware.

## Tests

From the backend directory, with its virtual environment active:

~~~powershell
python -m pytest
~~~
