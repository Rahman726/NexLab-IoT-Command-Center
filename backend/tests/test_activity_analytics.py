"""Phase 4 activity, analytics, and device overview API tests."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import ActivityEvent, Alert


def _device(client, name="Phase 4 test device"):
    project = client.post("/api/projects", json={"name": f"{name} project"})
    assert project.status_code == 201
    device = client.post("/api/devices", json={
        "name": name, "project_id": project.json()["id"], "connection_protocol": "mqtt",
        "capabilities": ["temperature_sensor", "humidity_sensor"],
    })
    assert device.status_code == 201
    return project.json(), device.json()


def test_activity_is_persistent_filtered_newest_first_and_paginated(client):
    project, device = _device(client)
    reading = client.post("/api/sensors/readings", json={
        "device_id": device["id"], "sensor_type": "temperature", "value": 24, "unit": "°C",
    })
    assert reading.status_code == 201

    page = client.get("/api/activity", params={"project_id": project["id"], "limit": 1, "offset": 0})
    assert page.status_code == 200
    payload = page.json()
    assert payload["total"] >= 3
    assert len(payload["items"]) == 1
    event = payload["items"][0]
    assert event["event_type"] == "telemetry.received"
    assert event["device_id"] == device["id"]
    assert event["project_id"] == project["id"]
    assert event["source"] == "api"
    next_page = client.get("/api/activity", params={"project_id": project["id"], "limit": 1, "offset": 1}).json()
    assert next_page["items"][0]["id"] < event["id"]

    by_device = client.get("/api/activity", params={"device_id": device["id"], "event_type": "telemetry.received"}).json()
    assert len(by_device["items"]) == 1
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert client.get("/api/activity", params={"start": future}).json()["total"] == 0
    assert client.get("/api/activity", params={"start": future, "end": "2020-01-01T00:00:00Z"}).status_code == 422


def test_alert_create_and_status_changes_record_activity(client):
    project, device = _device(client, "Alert activity sensor")
    created = client.post("/api/alerts", json={
        "device_id": device["id"], "title": "High temperature", "message": "Above the configured range.",
        "severity": "warning",
    })
    assert created.status_code == 201
    generated = client.get("/api/activity", params={
        "event_type": "alert.generated", "project_id": project["id"],
    }).json()["items"]
    assert len(generated) == 1
    assert generated[0]["device_id"] == device["id"]
    assert generated[0]["severity"] == "warning"

    updated = client.patch(f"/api/alerts/{created.json()['id']}", json={"status": "acknowledged"})
    assert updated.status_code == 200
    acknowledged = client.get("/api/activity", params={"event_type": "alert.acknowledged"}).json()["items"]
    assert len(acknowledged) == 1
    assert acknowledged[0]["device_id"] == device["id"]


def test_activity_survives_application_restart(tmp_path):
    database = tmp_path / "persistent-activity.sqlite"
    url = f"sqlite:///{database.as_posix()}"
    first_app = create_app(url, seed_data=False, mqtt_enabled=False)
    with TestClient(first_app) as first_client:
        response = first_client.post("/api/projects", json={"name": "Persistent event project"})
        assert response.status_code == 201
    first_app.state.engine.dispose()

    second_app = create_app(url, seed_data=False, mqtt_enabled=False)
    with TestClient(second_app) as second_client:
        page = second_client.get("/api/activity", params={"event_type": "project.created"})
        assert page.status_code == 200
        assert page.json()["total"] == 1
        assert page.json()["items"][0]["project_id"] == response.json()["id"]
    second_app.state.engine.dispose()


def test_analytics_uses_stored_values_filters_and_reports_unavailable_uptime(client):
    project, device = _device(client, "Analytics sensor")
    other_project, other_device = _device(client, "Other analytics sensor")
    now = datetime.now(timezone.utc)
    values = [(device, "temperature", 22.0, "°C"), (device, "temperature", 26.0, "°C"),
              (device, "humidity", 48.0, "%"), (device, "battery", 84.0, "%"),
              (other_device, "temperature", 99.0, "°C")]
    for index, (target, sensor, value, unit) in enumerate(values):
        response = client.post("/api/sensors/readings", json={
            "device_id": target["id"], "sensor_type": sensor, "value": value, "unit": unit,
            "recorded_at": (now - timedelta(minutes=10 - index)).isoformat(),
        })
        assert response.status_code == 201

    start = (now - timedelta(days=1)).isoformat()
    end = (now + timedelta(minutes=1)).isoformat()
    result = client.get("/api/analytics/overview", params={
        "project_id": project["id"], "device_id": device["id"], "start": start, "end": end,
    })
    assert result.status_code == 200
    analytics = result.json()
    assert analytics["summary"]["total_readings"] == 4
    assert analytics["summary"]["sensors"]["temperature"]["average"] == 24
    assert analytics["summary"]["sensors"]["temperature"]["latest"]["value"] == 26
    assert analytics["summary"]["sensors"]["battery"]["count"] == 1
    assert analytics["uptime"] == [{
        "device_id": device["id"], "available": False, "percent": None,
        "seconds_online": None, "seconds_observed": 0, "coverage_from": None,
    }]
    assert analytics["telemetry_volume"] and all(bucket["count"] > 0 for bucket in analytics["telemetry_volume"])
    assert client.get("/api/analytics/overview", params={"start": end, "end": start}).status_code == 422


def test_analytics_calculates_only_observed_connection_intervals(client):
    _, device = _device(client, "Uptime sensor")
    now = datetime.now(timezone.utc)
    connected_at = now - timedelta(hours=2)
    disconnected_at = now - timedelta(hours=1)
    with client.app.state.session_factory() as session:
        session.add_all([
            ActivityEvent(event_type="device.connected", description="Connected", device_id=device["id"],
                          project_id=device["project_id"], source="mqtt", created_at=connected_at),
            ActivityEvent(event_type="device.disconnected", description="Disconnected", device_id=device["id"],
                          project_id=device["project_id"], source="mqtt", created_at=disconnected_at),
        ])
        session.commit()
    report = client.get("/api/analytics/overview", params={
        "device_id": device["id"], "start": connected_at.isoformat(), "end": now.isoformat(),
    }).json()
    assert report["uptime"][0]["available"] is True
    assert report["uptime"][0]["percent"] == 50.0
    assert report["uptime"][0]["seconds_observed"] > 7000


def test_device_overview_has_scoped_latest_history_alerts_and_adapter(client):
    project, device = _device(client, "Detail sensor")
    client.post("/api/sensors/readings", json={"device_id": device["id"], "sensor_type": "temperature", "value": 21.5, "unit": "°C"})
    with client.app.state.session_factory() as session:
        session.add(Alert(device_id=device["id"], title="Detail test alert", message="Stored test alert", severity="info"))
        session.commit()
    response = client.get(f"/api/devices/{device['id']}/overview")
    assert response.status_code == 200
    overview = response.json()
    assert overview["device"]["id"] == device["id"]
    assert overview["device"]["project"]["id"] == project["id"]
    assert overview["device"]["last_seen_at"] is not None
    assert overview["adapter"]["id"] == "mqtt_ingestion"
    assert overview["latest_telemetry"][0]["value"] == 21.5
    assert overview["readings"][0]["source"] == "api"
    assert overview["alerts"][0]["title"] == "Detail test alert"
    assert overview["connection_history"] == []


def test_empty_analytics_uses_empty_series_and_no_fake_values(client):
    result = client.get("/api/analytics/overview").json()
    assert result["summary"]["total_readings"] == 0
    assert result["summary"]["sensors"] == {}
    assert result["series"] == {}
    assert result["telemetry_volume"] == []
