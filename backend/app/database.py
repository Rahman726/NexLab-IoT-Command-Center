"""SQLAlchemy engine, session factory, and request-scoped session dependency."""

from collections.abc import Generator
from pathlib import Path

from fastapi import Request
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


_SQLITE_DEVICE_COLUMNS = {
    "category": "VARCHAR(32) NOT NULL DEFAULT 'custom'",
    "manufacturer": "VARCHAR(100)",
    "model": "VARCHAR(100)",
    "connection_protocol": "VARCHAR(32) NOT NULL DEFAULT 'custom'",
    "metadata": "JSON NOT NULL DEFAULT '{}'",
    "capabilities": "JSON NOT NULL DEFAULT '[]'",
}

_SQLITE_DEVICE_CREDENTIAL_COLUMNS = {
    "purpose": "VARCHAR(32) NOT NULL DEFAULT 'mqtt_ingest'",
}

_SQLITE_SENSOR_READING_COLUMNS = {
    "source": "VARCHAR(16) NOT NULL DEFAULT 'api'",
}

_SQLITE_DEVICE_LIFECYCLE_COLUMNS = {
    "last_seen_at": "DATETIME",
    "archived_at": "DATETIME",
}


def upgrade_existing_schema(engine) -> None:
    """Apply additive SQLite migrations while keeping existing records intact."""
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as connection:
        inspector = inspect(connection)
        if inspector.has_table("devices"):
            existing = {column["name"] for column in inspector.get_columns("devices")}
            for name, definition in _SQLITE_DEVICE_COLUMNS.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE devices ADD COLUMN {name} {definition}"))
        inspector = inspect(connection)
        if inspector.has_table("sensor_readings"):
            connection.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_sensor_device_time "
                "ON sensor_readings (device_id, recorded_at)"
            ))
        inspector = inspect(connection)
        if inspector.has_table("device_credentials"):
            existing = {column["name"] for column in inspector.get_columns("device_credentials")}
            for name, definition in _SQLITE_DEVICE_CREDENTIAL_COLUMNS.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE device_credentials ADD COLUMN {name} {definition}"))
        inspector = inspect(connection)
        if inspector.has_table("sensor_readings"):
            existing = {column["name"] for column in inspector.get_columns("sensor_readings")}
            for name, definition in _SQLITE_SENSOR_READING_COLUMNS.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE sensor_readings ADD COLUMN {name} {definition}"))
        inspector = inspect(connection)
        if inspector.has_table("devices"):
            existing = {column["name"] for column in inspector.get_columns("devices")}
            for name, definition in _SQLITE_DEVICE_LIFECYCLE_COLUMNS.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE devices ADD COLUMN {name} {definition}"))


def create_database_engine(database_url: str):
    url = make_url(database_url)
    connect_args: dict[str, object] = {}
    engine_options: dict[str, object] = {}

    if url.get_backend_name() == "sqlite":
        connect_args["check_same_thread"] = False
        database_name = url.database
        if database_name and database_name != ":memory:" and not database_name.startswith("file:"):
            database_path = Path(database_name)
            if not database_path.is_absolute():
                database_path = database_path.resolve()
            database_path.parent.mkdir(parents=True, exist_ok=True)
            url = url.set(database=str(database_path))
        elif database_name in {None, "", ":memory:"}:
            engine_options["poolclass"] = StaticPool

    return create_engine(url, connect_args=connect_args, **engine_options)


def create_session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db(request: Request) -> Generator[Session, None, None]:
    session_factory = request.app.state.session_factory
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
