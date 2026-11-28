"""SQLAlchemy engine, session factory, and request-scoped session dependency."""

from collections.abc import Generator
from pathlib import Path

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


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
