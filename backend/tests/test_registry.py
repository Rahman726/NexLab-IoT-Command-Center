"""Universal device registry and additive migration API tests."""

from sqlalchemy import create_engine, inspect, text

from app.database import upgrade_existing_schema


def _project(client):
    response = client.post("/api/projects", json={"name": "Registry lab"})
    assert response.status_code == 201
    return response.json()


def test_device_registration_details_options_and_adapter_catalog(client):
    project = _project(client)
    create_response = client.post(
        "/api/devices",
        json={
            "project_id": project["id"],
            "name": "North bench sensor",
            "device_type": "environmental_sensor",
            "category": "esp32",
            "manufacturer": "Sample manufacturer",
            "model": "Board sample 1",
            "connection_protocol": "mqtt",
            "status": "connecting",
            "metadata": {"room": "North bench", "sample": True},
            "capabilities": ["temperature_sensor", "humidity_sensor"],
        },
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["category"] == "esp32"
    assert created["connection_protocol"] == "mqtt"
    assert created["capabilities"] == ["temperature_sensor", "humidity_sensor"]
    assert created["metadata"] == {"room": "North bench", "sample": True}
    assert "credential" not in created and "secret" not in created

    detail_response = client.get(f"/api/devices/{created['id']}")
    assert detail_response.status_code == 200
    assert detail_response.json()["project"] == {"id": project["id"], "name": "Registry lab"}

    options = client.get("/api/device-options").json()
    assert {option["value"] for option in options["categories"]} == {
        "esp32", "raspberry_pi", "arduino", "stm32", "robotics", "vehicle", "custom"
    }
    assert {option["value"] for option in options["protocols"]} >= {
        "mqtt", "http_rest", "websocket", "bluetooth_classic", "ble", "serial", "custom"
    }
    assert "other_sensor" in {option["value"] for option in options["capabilities"]}
    adapters = client.get("/api/adapters").json()
    assert any(adapter["id"] == "esp32" and adapter["mode"] == "interface_only" for adapter in adapters)
    assert any(adapter["id"] == "mqtt_generic" and adapter["mode"] == "simulated" for adapter in adapters)


def test_registry_rejects_secret_metadata_and_invalid_capabilities(client):
    project = _project(client)
    response = client.post(
        "/api/devices",
        json={
            "project_id": project["id"],
            "name": "Safe metadata validation",
            "metadata": {"nested": {"api_token": "must-not-be-echoed"}},
        },
    )
    assert response.status_code == 422
    assert "must-not-be-echoed" not in response.text

    invalid_category = client.post(
        "/api/devices",
        json={"name": "Unknown family", "category": "unknown_board"},
    )
    assert invalid_category.status_code == 422

    duplicate_capability = client.post(
        "/api/devices",
        json={
            "name": "Duplicate capabilities",
            "capabilities": ["camera", "camera"],
        },
    )
    assert duplicate_capability.status_code == 422


def test_other_sensor_capability_is_offered_validated_and_persisted(client):
    options_response = client.get("/api/device-options")
    assert options_response.status_code == 200
    other_sensor = next(
        option for option in options_response.json()["capabilities"]
        if option["value"] == "other_sensor"
    )
    assert other_sensor["label"] == "Other Sensor"

    created = client.post(
        "/api/devices",
        json={"name": "Phase 3 Other Sensor Test", "capabilities": [other_sensor["value"]]},
    )
    assert created.status_code == 201
    assert created.json()["capabilities"] == ["other_sensor"]

    listed = client.get(f"/api/devices/{created.json()['id']}")
    assert listed.status_code == 200
    assert listed.json()["capabilities"] == ["other_sensor"]


def test_registry_redacts_sensitive_keys_from_legacy_metadata(client):
    from app.models import Device

    created = client.post("/api/devices", json={"name": "Legacy metadata entry"}).json()
    with client.app.state.session_factory() as session:
        device = session.get(Device, created["id"])
        device.metadata_json = {
            "room": "Test area",
            "nested": {"access_token": "legacy-private-value", "note": "kept"},
        }
        session.commit()

    response = client.get(f"/api/devices/{created['id']}")
    assert response.status_code == 200
    assert response.json()["metadata"] == {"room": "Test area", "nested": {"note": "kept"}}
    assert "legacy-private-value" not in response.text


def test_device_details_returns_not_found_for_unknown_id(client):
    response = client.get("/api/devices/987654")
    assert response.status_code == 404


def test_device_update_archive_restore_preserves_telemetry(client):
    created = client.post("/api/devices", json={
        "name": "Archive lifecycle test", "capabilities": ["temperature_sensor"],
    }).json()
    reading = client.post("/api/sensors/readings", json={
        "device_id": created["id"], "sensor_type": "temperature", "value": 20.5, "unit": "°C",
    })
    assert reading.status_code == 201

    updated = client.patch(f"/api/devices/{created['id']}", json={"name": "Updated lifecycle test"})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated lifecycle test"
    assert updated.json()["last_seen_at"] is not None

    archived = client.delete(f"/api/devices/{created['id']}")
    assert archived.status_code == 204
    assert all(row["id"] != created["id"] for row in client.get("/api/devices").json())
    archived_rows = client.get("/api/devices", params={"include_archived": "true"}).json()
    assert any(row["id"] == created["id"] and row["archived_at"] for row in archived_rows)
    assert client.get("/api/sensors/readings", params={"device_id": created["id"]}).json()[0]["id"] == reading.json()["id"]

    restored = client.post(f"/api/devices/{created['id']}/restore")
    assert restored.status_code == 200
    assert restored.json()["archived_at"] is None
    assert any(row["id"] == created["id"] for row in client.get("/api/devices").json())


def test_phase_two_device_table_migrates_additively():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE devices ("
                "id INTEGER PRIMARY KEY, project_id INTEGER, name VARCHAR(100) NOT NULL, "
                "device_type VARCHAR(50) NOT NULL, location VARCHAR(160), "
                "status VARCHAR(16) NOT NULL, created_at DATETIME NOT NULL)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO devices (id, name, device_type, status, created_at) "
                "VALUES (1, 'Existing node', 'sensor', 'offline', CURRENT_TIMESTAMP)"
            )
        )

    upgrade_existing_schema(engine)
    column_names = {column["name"] for column in inspect(engine).get_columns("devices")}
    assert {"category", "manufacturer", "model", "connection_protocol", "metadata", "capabilities", "last_seen_at", "archived_at"} <= column_names
    with engine.connect() as connection:
        migrated = connection.execute(text("SELECT category, connection_protocol, metadata, capabilities FROM devices WHERE id=1")).one()
    assert migrated.category == "custom"
    assert migrated.connection_protocol == "custom"
    assert migrated.metadata == "{}"
    assert migrated.capabilities == "[]"
    engine.dispose()


def test_phase_three_point_five_schema_migration_preserves_readings_and_hashes():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE devices (id INTEGER PRIMARY KEY, name VARCHAR(100) NOT NULL, "
            "device_type VARCHAR(50) NOT NULL, status VARCHAR(16) NOT NULL, created_at DATETIME NOT NULL)"
        ))
        connection.execute(text(
            "CREATE TABLE sensor_readings (id INTEGER PRIMARY KEY, device_id INTEGER NOT NULL, "
            "sensor_type VARCHAR(50) NOT NULL, value FLOAT NOT NULL, unit VARCHAR(16) NOT NULL, recorded_at DATETIME NOT NULL)"
        ))
        connection.execute(text(
            "CREATE TABLE device_credentials (id INTEGER PRIMARY KEY, device_id INTEGER NOT NULL, "
            "credential_hash VARCHAR(64) NOT NULL, credential_prefix VARCHAR(12) NOT NULL, "
            "created_at DATETIME NOT NULL, revoked_at DATETIME)"
        ))
        connection.execute(text(
            "INSERT INTO devices VALUES (1, 'Existing sensor', 'sensor', 'online', CURRENT_TIMESTAMP)"
        ))
        connection.execute(text(
            "INSERT INTO sensor_readings VALUES (7, 1, 'temperature', 21.5, '°C', CURRENT_TIMESTAMP)"
        ))
        connection.execute(text(
            "INSERT INTO device_credentials VALUES (9, 1, 'hash-kept', 'prefix', CURRENT_TIMESTAMP, NULL)"
        ))

    upgrade_existing_schema(engine)
    with engine.connect() as connection:
        reading = connection.execute(text(
            "SELECT id, value, source FROM sensor_readings WHERE id=7"
        )).one()
        credential = connection.execute(text(
            "SELECT id, credential_hash, purpose FROM device_credentials WHERE id=9"
        )).one()
    assert (reading.id, reading.value, reading.source) == (7, 21.5, "api")
    assert (credential.id, credential.credential_hash, credential.purpose) == (9, "hash-kept", "mqtt_ingest")
    engine.dispose()
