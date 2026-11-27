# Project Overview

## Purpose

NexLab IoT Command Center is a planned IoT monitoring and device management platform. Its purpose is to bring device inventory, connectivity, telemetry, alerts, and supported management actions into a unified operator experience.

## Scope for the initial foundation

This first repository version establishes documentation and directory boundaries only. It does not contain a dashboard, backend service, device firmware, APIs, or deployed infrastructure.

## Intended components

### Frontend (`frontend/`)

Planned web interface for device inventory, status, telemetry charts, alerts, and management workflows.

### Backend (`backend/`)

Planned API and service layer for device records, telemetry ingestion, alert rules, user access, and validated device commands.

### Firmware (`firmware/`)

Planned embedded client code and examples for supported boards such as ESP32. Firmware will communicate through defined, authenticated messaging contracts.

### Documentation (`docs/`)

Architecture notes, API and message contracts, setup guidance, and operational documentation.

## High-level data flow

1. A device reports telemetry and connection events to an MQTT broker.
2. Backend services validate incoming messages and associate them with registered devices.
3. Valid telemetry and events are stored for current status and historical review.
4. The frontend reads authorized data through the backend API.
5. A user action is validated by the backend before any supported device command is sent through the broker.

## Planned technology direction

- React, TypeScript, and Vite for the frontend.
- Python and FastAPI for backend APIs and ingestion services.
- MQTT for device messaging.
- PostgreSQL for device records and application data; time-series needs remain to be evaluated.
- ESP32-compatible C++ firmware, with PlatformIO or Arduino tooling.
- Docker Compose for a repeatable local development environment.

These choices are proposals, not implementation commitments.

## Security principles to address during implementation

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
