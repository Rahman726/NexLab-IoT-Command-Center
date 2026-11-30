# MQTT local development (Phase 3.5)

The backend can optionally subscribe to Eclipse Mosquitto using Paho MQTT. The feature is disabled by default so the existing startup remains usable without a broker:

```powershell
cd frontend
node scripts/dev-full.js
```

The frontend remains at `http://127.0.0.1:5174`, FastAPI at `http://127.0.0.1:8003`, and Vite proxies API and WebSocket traffic. MQTT does not change that startup command.

## Start the local broker

Docker Desktop with Compose is required for the bundled broker:

```powershell
docker compose -f docker-compose.mqtt.yml up -d
```

The sample broker listens only on loopback port 1883 and permits anonymous broker connections for local simulation. Per-device message credentials are still required by the backend. This sample is not safe for a shared network or real device fleet; do not expose it publicly. For a remote/shared broker, configure broker accounts and TLS.

## Backend environment

Install the Python dependency in the existing backend virtual environment:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Environment variable settings (set them in the same PowerShell window used to start the full stack):

| Variable | Default | Purpose |
| --- | --- | --- |
| `MQTT_ENABLED` | `false` | Start the optional broker subscriber |
| `MQTT_BROKER_HOST` | `127.0.0.1` | Broker host |
| `MQTT_BROKER_PORT` | `1883` | Broker port |
| `MQTT_USERNAME` | empty | Optional broker account name |
| `MQTT_PASSWORD` | empty | Optional broker password; never committed or logged |
| `MQTT_CLIENT_ID` | `nexlab-backend` | Backend subscriber ID |
| `MQTT_TLS_ENABLED` | `false` | Enable certificate-verified TLS |
| `MQTT_TLS_CA_CERTS` | empty | Optional CA bundle path for TLS verification |

You may copy `backend/.env.example` to `backend/.env` and edit that local file instead. The backend loads `backend/.env` automatically; it is ignored by Git. Keep real broker credentials out of the example file and source control.

Every concurrently running backend subscriber must use a distinct `MQTT_CLIENT_ID`. Brokers disconnect an existing client when a second connection reuses the same ID.

Example using the loopback Mosquitto container:

```powershell
$env:MQTT_ENABLED = "true"
$env:MQTT_BROKER_HOST = "127.0.0.1"
$env:MQTT_BROKER_PORT = "1883"
$env:MQTT_USERNAME = ""
$env:MQTT_PASSWORD = ""
$env:MQTT_TLS_ENABLED = "false"
cd ..\frontend
node scripts/dev-full.js
```

The app status appears in the dashboard header and from `GET /api/mqtt/status`. A connection status only shows broker reachability; readings remain identified individually as `MQTT` or `API` in chart and device history displays.

## Provision one device credential

First register the test device in Device Registry and note its ID (and project ID, if assigned). From a second terminal, issue a one-time local token:

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\provision_mqtt_credential.py --device-id 1
```

The command prints the token once to that local terminal. Store it securely; do not paste it into chat, source files, `.env.example`, or logs. Only a one-way SHA-256 hash is stored. This project currently has no user sign-in or credential revocation UI, so keep the API bound to localhost.

## Topic and message format

Only these inbound topics are subscribed:

```text
nexlab/devices/{device_id}/telemetry
nexlab/devices/{device_id}/status
```

Telemetry example (the message body matches the existing standardized `DeviceMessage`; the outer credential is transport authentication):

```json
{
  "credential": "<one-time device token>",
  "message": {
    "device_id": 1,
    "project_id": 1,
    "message_type": "telemetry",
    "telemetry": {
      "temperature_c": 23.7,
      "humidity_percent": 51.0,
      "battery": {"value": 3.9, "unit": "V"}
    },
    "status": "online",
    "metadata": {"source": "my-device"}
  }
}
```

The topic ID, message device ID, registered device/project, and per-device credential must all match. Telemetry metrics must be finite numbers with recognizable unit suffixes (`_c`, `_f`, `_percent`, `_pct`, `_m`, `_cm`, `_v`) or explicit `{ "value": number, "unit": "..." }` objects. Each stored record gets `source=mqtt`; readings accepted through REST retain `source=api`. After storage, MQTT readings use the existing `sensor_reading.created` WebSocket event. Status/heartbeat messages update device status. There are no MQTT command subscriptions or movement/flight controls.

## Simulate a publisher

Set the test device details in a second PowerShell window. For the token, use a secure prompt so it does not become part of the typed command history:

```powershell
$env:NEXLAB_DEVICE_ID = "1"
$env:NEXLAB_PROJECT_ID = "1"
$secureToken = Read-Host "Device token" -AsSecureString
$env:NEXLAB_DEVICE_CREDENTIAL = [System.Net.NetworkCredential]::new("", $secureToken).Password
cd backend
.\.venv\Scripts\python.exe scripts\mqtt_simulator.py
Remove-Item Env:NEXLAB_DEVICE_CREDENTIAL
Remove-Variable secureToken
```

The publisher sends a single sample temperature/humidity message. It prints only a success/failure message and never prints the token. This tests simulated messages, not a physical device.

## Safety and limits

- Keep broker login settings in process environment variables, never source code.
- Use TLS with certificate verification and broker-side user/ACL rules off the local machine.
- The MQTT device token is a bearer credential in the envelope; use TLS anywhere the broker traffic can leave the trusted local machine.
- The backend rejects malformed, oversized, mismatched, unknown-device, uncredentialed, and unauthorized payloads without echoing their contents.
- MQTT can ingest telemetry and status only. It does not receive or issue hardware commands.
- The browser status badge, REST data, and MQTT storage path do not mean real hardware has been connected or tested.
- FastAPI does not yet have application user authentication/authorization; this work is development-only, not production-ready security.
