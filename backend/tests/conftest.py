"""Pytest fixtures for isolated API integration tests."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    # API integration tests should not inherit the developer's real broker
    # settings. MQTT behavior is exercised explicitly with the dedicated tests.
    application = create_app("sqlite:///:memory:", seed_data=False, mqtt_enabled=False)
    with TestClient(application) as test_client:
        yield test_client
