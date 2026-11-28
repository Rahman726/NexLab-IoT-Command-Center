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


def upgrade_existing_schema(engine) -> None:
    """Add Phase 3 device fields to an existing Phase 2 SQLite database."""
    if engine.dialect.name != "sqlite" or not inspect(engine).has_table("devices"):
        return

    existing = {column["name"] for column in inspect(engine).get_columns("devices")}
    with engine.begin() as connection:
        for name, definition in _SQLITE_DEVICE_COLUMNS.items():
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
