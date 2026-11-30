"""Timezone normalization for UTC timestamps stored by SQLite."""

from datetime import datetime, timezone


def as_utc(value: datetime) -> datetime:
    """Interpret SQLite-naive values as UTC and convert aware values to UTC."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
