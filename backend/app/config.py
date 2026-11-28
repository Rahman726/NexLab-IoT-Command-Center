"""Environment-backed settings for the local development API."""

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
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
