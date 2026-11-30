"""Environment-backed settings for the local development API."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")
DEFAULT_DATABASE_PATH = BACKEND_DIR / "data" / "nexlab.db"
DEFAULT_DATABASE_URL = "sqlite:///" + DEFAULT_DATABASE_PATH.as_posix()


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS")
    if not raw:
        return [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
            "http://localhost:9000",
            "http://127.0.0.1:9000",
        ]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
CORS_ORIGINS = _read_origins()
SEED_DEMO_DATA = _read_bool("SEED_DEMO_DATA", True)

# MQTT stays opt-in so the existing local startup script remains useful without
# Docker/Mosquitto installed. Credentials are read only from the environment.
MQTT_ENABLED = _read_bool("MQTT_ENABLED", False)
MQTT_BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
MQTT_BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME") or None
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD") or None
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "nexlab-backend")
MQTT_TLS_ENABLED = _read_bool("MQTT_TLS_ENABLED", False)
MQTT_TLS_CA_CERTS = os.getenv("MQTT_TLS_CA_CERTS") or None
