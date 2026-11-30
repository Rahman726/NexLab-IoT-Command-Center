"""REST API and WebSocket behavior tests."""


def create_project_and_device(client):
    project_response = client.post(
        "/api/projects",
        json={"name": "Test lab", "description": "API test project"},
    )
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]

    device_response = client.post(
        "/api/devices",
        json={
            "project_id": project_id,
            "name": "Test sensor",
            "device_type": "environmental_sensor",
            "location": "Test room",
            "status": "online",
        },
    )
    assert device_response.status_code == 201
    return project_response.json(), device_response.json()


def test_health_endpoint_checks_database(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_project_device_reading_and_alert_list_endpoints(client):
    project, device = create_project_and_device(client)

    assert client.get("/api/projects").json()[0]["id"] == project["id"]
    assert client.get("/api/devices", params={"project_id": project["id"]}).json()[0]["id"] == device["id"]

    reading_response = client.post(
        "/api/sensors/readings",
        json={
            "device_id": device["id"],
            "sensor_type": "temperature",
            "value": 23.5,
            "unit": "°C",
        },
    )
    assert reading_response.status_code == 201
    reading = reading_response.json()
    assert reading["source"] == "api"

    readings_response = client.get(
        "/api/sensors/readings",
        params={"device_id": device["id"], "sensor_type": "temperature"},
    )
    assert readings_response.status_code == 200
    assert readings_response.json()[0]["id"] == reading["id"]
    assert client.get("/api/alerts").status_code == 200


def test_validation_duplicate_project_and_missing_references(client):
    assert client.post("/api/projects", json={"name": " "}).status_code == 422

    first = client.post("/api/projects", json={"name": "Unique project"})
    duplicate = client.post("/api/projects", json={"name": "Unique project"})
    assert first.status_code == 201
    assert duplicate.status_code == 409

    missing_project = client.post(
        "/api/devices",
        json={"project_id": 9999, "name": "Orphan", "device_type": "sensor"},
    )
    assert missing_project.status_code == 404

    missing_device_reading = client.post(
        "/api/sensors/readings",
        json={"device_id": 9999, "sensor_type": "temperature", "value": 21, "unit": "°C"},
    )
    assert missing_device_reading.status_code == 404

    non_finite_reading = client.post(
        "/api/sensors/readings",
        json={"device_id": 9999, "sensor_type": "temperature", "value": "NaN", "unit": "°C"},
    )
    assert non_finite_reading.status_code == 422


def test_sensor_reading_broadcasts_to_websocket(client):
    _, device = create_project_and_device(client)

    with client.websocket_connect("/ws/sensors") as websocket:
        response = client.post(
            "/api/sensors/readings",
            json={
                "device_id": device["id"],
                "sensor_type": "humidity",
                "value": 48,
                "unit": "%",
            },
        )
        assert response.status_code == 201
        event = websocket.receive_json()

    assert event["type"] == "sensor_reading.created"
    assert event["data"]["device_id"] == device["id"]
    assert event["data"]["value"] == 48


def test_frontend_contract_registry_persistence_and_alert_shapes(client):
    project_response = client.post("/api/projects", json={"name": "Frontend contract lab"})
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]
    options = client.get("/api/device-options")
    assert options.status_code == 200
    assert {"categories", "protocols", "statuses", "capabilities"} <= options.json().keys()

    created = client.post("/api/devices", json={
        "project_id": project_id,
        "name": "Contract temperature sensor",
        "device_type": "sensor",
        "category": "esp32",
        "connection_protocol": "http_rest",
        "status": "online",
        "capabilities": ["temperature_sensor"],
    })
    assert created.status_code == 201
    device_id = created.json()["id"]
    assert any(row["id"] == device_id for row in client.get("/api/devices").json())
    detail = client.get(f"/api/devices/{device_id}")
    assert detail.status_code == 200
    assert detail.json()["project"]["id"] == project_id
    assert detail.json()["capabilities"] == ["temperature_sensor"]

    reading = client.post("/api/sensors/readings", json={
        "device_id": device_id, "sensor_type": "temperature", "value": 22.4, "unit": "°C",
    })
    assert reading.status_code == 201
    assert any(row["id"] == reading.json()["id"] for row in client.get("/api/sensors/readings?limit=200").json())
    alerts = client.get("/api/alerts?limit=100")
    assert alerts.status_code == 200
    if alerts.json():
        assert {"id", "title", "message", "severity", "status", "created_at"} <= alerts.json()[0].keys()


def test_development_seed_is_idempotent():
    from fastapi.testclient import TestClient

    from app.main import create_app

    application = create_app("sqlite:///:memory:", seed_data=True)
    with TestClient(application) as seeded_client:
        from app.services.seed import seed_database

        seed_database(application.state.session_factory)
        assert len(seeded_client.get("/api/projects").json()) == 1
        assert len(seeded_client.get("/api/devices").json()) == 3
        assert len(seeded_client.get("/api/sensors/readings").json()) == 4
        assert len(seeded_client.get("/api/alerts").json()) == 2


def test_project_update_and_delete_preserve_associated_device(client):
    project, device = create_project_and_device(client)
    updated = client.patch(f"/api/projects/{project['id']}", json={"description": "Updated notes"})
    assert updated.status_code == 200
    assert updated.json()["description"] == "Updated notes"

    deleted = client.delete(f"/api/projects/{project['id']}")
    assert deleted.status_code == 204
    preserved_device = client.get(f"/api/devices/{device['id']}")
    assert preserved_device.status_code == 200
    assert preserved_device.json()["project_id"] is None


def test_alert_status_actions_and_validation(client):
    _, device = create_project_and_device(client)
    with client.app.state.session_factory() as session:
        from app.models import Alert

        alert = Alert(device_id=device["id"], title="Test alert", message="Test-only alert")
        session.add(alert)
        session.commit()
        alert_id = alert.id

    acknowledged = client.patch(f"/api/alerts/{alert_id}", json={"status": "acknowledged"})
    assert acknowledged.status_code == 200
    assert acknowledged.json()["status"] == "acknowledged"
    assert client.get("/api/alerts", params={"status": "acknowledged"}).json()[0]["id"] == alert_id
    assert client.patch(f"/api/alerts/{alert_id}", json={"status": "bad-status"}).status_code == 422
