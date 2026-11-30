"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.api.router import api_router
from app.api.routes.sensors import websocket_router
from app.config import (
    CORS_ORIGINS, DATABASE_URL, MQTT_BROKER_HOST, MQTT_BROKER_PORT,
    MQTT_CLIENT_ID, MQTT_ENABLED, MQTT_PASSWORD, MQTT_TLS_CA_CERTS,
    MQTT_TLS_ENABLED, MQTT_USERNAME, SEED_DEMO_DATA,
)
from app.database import create_database_engine, create_session_factory, upgrade_existing_schema
from app.models import Base
from app.services.seed import seed_database
from app.services.mqtt_client import MQTTClientService

logger = logging.getLogger(__name__)


def create_app(
    database_url: str | None = None,
    *,
    seed_data: bool | None = None,
    mqtt_enabled: bool | None = None,
    mqtt_client_factory=None,
) -> FastAPI:
    engine = create_database_engine(database_url or DATABASE_URL)
    session_factory: sessionmaker = create_session_factory(engine)
    should_seed = SEED_DEMO_DATA if seed_data is None else seed_data
    mqtt_service = MQTTClientService(
        session_factory,
        enabled=MQTT_ENABLED if mqtt_enabled is None else mqtt_enabled,
        host=MQTT_BROKER_HOST,
        port=MQTT_BROKER_PORT,
        username=MQTT_USERNAME,
        password=MQTT_PASSWORD,
        client_id=MQTT_CLIENT_ID,
        tls_enabled=MQTT_TLS_ENABLED,
        tls_ca_certs=MQTT_TLS_CA_CERTS,
        client_factory=mqtt_client_factory,
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        upgrade_existing_schema(engine)
        Base.metadata.create_all(bind=engine)
        if should_seed:
            seed_database(session_factory)
        application.state.mqtt_service = mqtt_service
        await mqtt_service.start()
        try:
            yield
        finally:
            await mqtt_service.stop()
        engine.dispose()

    application = FastAPI(
        title="NexLab IoT Command Center API",
        description=(
            "Local registry API with optional authenticated MQTT telemetry ingestion. "
            "Physical device compatibility and production security are not certified."
        ),
        version="0.3.5",
        lifespan=lifespan,
    )
    application.state.engine = engine
    application.state.session_factory = session_factory
    application.state.mqtt_service = mqtt_service

    application.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @application.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error(
            "Database operation failed for %s (%s)",
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=503,
            content={"detail": "Database operation failed."},
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Do not echo submitted values (which may contain credentials) in validation responses.
        safe_errors = [
            {key: value for key, value in error.items() if key not in {"input", "ctx"}}
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": safe_errors})

    application.include_router(api_router)
    application.include_router(websocket_router)
    return application


app = create_app()
