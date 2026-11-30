"""Top-level API router."""

from fastapi import APIRouter

from app.api.routes import activity, alerts, analytics, device_registry, devices, health, projects, sensors

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(activity.router)
api_router.include_router(analytics.router)
api_router.include_router(projects.router)
api_router.include_router(devices.router)
api_router.include_router(device_registry.router)
api_router.include_router(sensors.router)
api_router.include_router(alerts.router)
