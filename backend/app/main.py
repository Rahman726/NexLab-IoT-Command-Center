"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.api.router import api_router
from app.api.routes.sensors import websocket_router
from app.config import CORS_ORIGINS, DATABASE_URL, SEED_DEMO_DATA
from app.database import create_database_engine, create_session_factory
from app.models import Base
from app.services.seed import seed_database

logger = logging.getLogger(__name__)


def create_app(
    database_url: str | None = None,
    *,
    seed_data: bool | None = None,
) -> FastAPI:
    engine = create_database_engine(database_url or DATABASE_URL)
    session_factory: sessionmaker = create_session_factory(engine)
    should_seed = SEED_DEMO_DATA if seed_data is None else seed_data

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(bind=engine)
        if should_seed:
            seed_database(session_factory)
        yield
        engine.dispose()

    application = FastAPI(
        title="NexLab IoT Command Center API",
        description="Local Phase 2 API with SQLite sample data. No hardware or MQTT integration.",
        version="0.2.0",
        lifespan=lifespan,
    )
    application.state.engine = engine
    application.state.session_factory = session_factory

    application.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @application.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("Database operation failed for %s", request.url.path)
        return JSONResponse(
            status_code=503,
            content={"detail": "Database operation failed."},
        )

    application.include_router(api_router)
    application.include_router(websocket_router)
    return application


app = create_app()
