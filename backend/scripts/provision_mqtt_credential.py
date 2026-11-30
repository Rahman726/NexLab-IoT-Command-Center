"""Issue one local MQTT ingestion credential for a registered device."""

import argparse
import json
import sys
from pathlib import Path

# Support the documented direct invocation from backend/ as well as module use.
if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.config import DATABASE_URL
from app.database import create_database_engine, create_session_factory, upgrade_existing_schema
from app.models import Base, Device, DeviceCredential
from app.services.device_credentials import issue_credential_material


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device-id", required=True, type=int)
    args = parser.parse_args()
    engine = create_database_engine(DATABASE_URL)
    upgrade_existing_schema(engine)
    Base.metadata.create_all(bind=engine)
    session_factory = create_session_factory(engine)
    try:
        with session_factory() as session:
            device = session.get(Device, args.device_id)
            if device is None:
                print("Device ID is not registered.", file=sys.stderr)
                return 2
            existing = session.scalar(
                select(DeviceCredential.id).where(
                    DeviceCredential.device_id == args.device_id,
                    DeviceCredential.purpose == "mqtt_ingest",
                    DeviceCredential.revoked_at.is_(None),
                )
            )
            if existing is not None:
                print("Device already has an active MQTT credential.", file=sys.stderr)
                return 2
            material = issue_credential_material()
            session.add(
                DeviceCredential(
                    device_id=device.id,
                    credential_hash=material.digest,
                    credential_prefix=material.prefix,
                    purpose="mqtt_ingest",
                )
            )
            session.commit()
        # This is a one-time local provisioning display, not an application log.
        print(json.dumps({"device_id": args.device_id, "credential": material.secret}))
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
