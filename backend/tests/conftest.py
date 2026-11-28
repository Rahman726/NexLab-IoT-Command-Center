"""Pytest fixtures for isolated API integration tests."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    application = create_app("sqlite:///:memory:", seed_data=False)
    with TestClient(application) as test_client:
        yield test_client
