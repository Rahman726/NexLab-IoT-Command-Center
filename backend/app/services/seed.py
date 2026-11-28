"""Idempotent development-only seed data."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.models import Alert, Device, Project, SensorReading


def seed_database(session_factory: sessionmaker) -> None:
    with session_factory() as session:
        if session.scalar(select(Project.id).limit(1)) is not None:
            return

        project = Project(
            name="Demo Smart Home",
            description="Sample project for local API development.",
        )
        session.add(project)
        session.flush()

        living_room = Device(
            project_id=project.id,
            name="Living Room Hub",
            device_type="environmental_sensor",
            category="custom",
            connection_protocol="custom",
            metadata_json={"zone": "A", "sample": True},
            capabilities=["temperature_sensor", "humidity_sensor", "battery_monitor"],
            location="Main residence · Zone A",
            status="online",
        )
        greenhouse = Device(
            project_id=project.id,
            name="Greenhouse Sensor",
            device_type="environmental_sensor",
            category="custom",
            connection_protocol="custom",
            metadata_json={"zone": "B", "sample": True},
            capabilities=["temperature_sensor", "humidity_sensor"],
            location="Garden · Zone B",
            status="online",
        )
        workshop = Device(
            project_id=project.id,
            name="Workshop Node",
            device_type="environmental_sensor",
            category="custom",
            connection_protocol="custom",
            metadata_json={"zone": "C", "sample": True},
            capabilities=["battery_monitor"],
            location="Workshop · Zone C",
            status="offline",
        )
        session.add_all([living_room, greenhouse, workshop])
        session.flush()

        now = datetime.now(timezone.utc)
        session.add_all(
            [
                SensorReading(
                    device_id=living_room.id,
                    sensor_type="temperature",
                    value=22.8,
                    unit="°C",
                    recorded_at=now - timedelta(minutes=2),
                ),
                SensorReading(
                    device_id=living_room.id,
                    sensor_type="humidity",
                    value=46,
                    unit="%",
                    recorded_at=now - timedelta(minutes=2),
                ),
                SensorReading(
                    device_id=greenhouse.id,
                    sensor_type="temperature",
                    value=27.4,
                    unit="°C",
                    recorded_at=now - timedelta(minutes=1),
                ),
                SensorReading(
                    device_id=greenhouse.id,
                    sensor_type="humidity",
                    value=68,
                    unit="%",
                    recorded_at=now - timedelta(minutes=1),
                ),
            ]
        )
        session.add_all(
            [
                Alert(
                    device_id=greenhouse.id,
                    title="Temperature rising",
                    message="Greenhouse temperature is above the sample threshold.",
                    severity="warning",
                ),
                Alert(
                    device_id=workshop.id,
                    title="Device offline",
                    message="Workshop Node is shown offline in the development seed.",
                    severity="info",
                ),
            ]
        )
        session.commit()
