# Phase 4 — Activity History, Analytics, and Device Details

Phase 4 extends the existing FastAPI, SQLAlchemy, SQLite, React, and WebSocket application. It is an additive implementation; it does not replace the device registry or MQTT pipeline.

## Activity history

`ActivityEvent` rows are append-only records in `activity_events`. Each has an event type, human-readable description, optional device/project identifiers, UTC timestamp, optional severity, and source. Device/project IDs intentionally are not foreign keys so an audit event remains readable after an associated project is deleted or a device is archived.

Events are written in the same SQLite transaction as the operation they describe. Current sources include device/project API changes, alert creation and status changes, API/MQTT telemetry ingestion, MQTT connection state, and device connection transitions from MQTT status messages. Event history starts when this feature is active; previous rows are not backfilled. No activity is created for a page view. Device command activity is not present because commands are not implemented.

`GET /api/activity` supports `event_type`, `device_id`, `project_id`, `start`, `end`, `limit` (1–200), and `offset`. Its response is `{ items, total, limit, offset }`, ordered by timestamp and event ID newest first. The database has indexes for creation time, event type/time, device/time, and project/time.

The Activity History page provides these filters and paging. The dashboard shows the latest six actual events. Empty/error/loading states are separate; it does not construct synthetic timeline entries.

## Analytics

`GET /api/analytics/overview` accepts `start`, `end`, `device_id`, `project_id`, and `limit` (1–10,000; defaults to the latest 30 days and 2,000 returned readings). The response contains:

- `summary.total_readings`, `returned_readings`, and `truncated`.
- Per-sensor count, min, max, average, unit, and latest recorded value.
- Time-ordered sensor series with each reading's device and source.
- Telemetry volume per day and Phase 4 telemetry communication-event counts per day.
- Current active-device status counts from registry status fields.
- Uptime estimates only over periods covered by stored connected/disconnected transitions.

The metrics are derived from persisted sensor and activity rows. A missing battery series is unavailable, not zero. Uptime without observed connection history is unavailable; the application does not guess start states or backfill transitions. Communication history is available from the start of Phase 4 logging, not reconstructed from older sensor rows. Sensor series may be truncated at the configured limit; summary aggregates and `total_readings` still describe the full filtered date range.

The Analytics page filters by date, project, and device and renders temperature/humidity history, battery only when stored, daily volume, communication history, status totals, and observed uptime. Dashboard sensor charts and summary cards continue to use actual API telemetry. Preview control switches remain explicitly local-only.

## Device overview

`GET /api/devices/{device_id}/overview` returns the device and project, adapter descriptor, latest available reading per sensor type, up to 50 newest readings after optional `start`/`end` filters, related alerts, and recorded connection events. The API response uses the existing reading `source` (`api` or `mqtt`) and never contains device credentials. The page subscribes to the existing `/ws/sensors` channel and shows supported fields only; it does not invent battery, signal strength, or last-seen values.

## Database changes and preservation

Startup retains existing additive SQLite column migration and creates missing SQLAlchemy tables. Phase 4 introduces `activity_events` and indexes for event queries, plus an index on sensor device/time. There is no data reset, table drop, or seed-generated activity. Existing device, project, alert, credential, and sensor rows are preserved.

## API summary

- `GET /api/activity`
- `GET /api/analytics/overview`
- `GET /api/devices/{device_id}/overview`
- `POST /api/alerts` and `PATCH /api/alerts/{alert_id}` record alert lifecycle events.
- Existing MQTT-authenticated sensor ingestion persists rows and broadcasts through `/ws/sensors` as before.

## Current boundaries

- MQTT remains optional and depends on the configured broker and per-device credential. An online broker status alone does not certify a hardware adapter.
- ESP32, Raspberry Pi, Arduino, BLE, serial, and external WebSocket device transports remain interfaces unless separately implemented.
- The API has no user authentication/authorization and is not production-secure.
- There is no automatic alert-rule engine, real hardware command interface, vehicle movement control, or flight-control functionality.
- Device status totals are the current values stored in the registry. Uptime is a separate, historical calculation that requires observed transitions.
