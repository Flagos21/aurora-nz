"""All timestamps are stored as naive UTC datetimes so SQLite and Postgres behave the same."""

from datetime import UTC, datetime


def parse_utc(value: str) -> datetime:
    """Parse SWPC / Open-Meteo style timestamps ("2026-12-16 17:00:00.000", ISO 8601, "...Z")."""
    text = value.strip().replace(" ", "T")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    return to_naive_utc(parsed)


def to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is not None:
        value = value.astimezone(UTC).replace(tzinfo=None)
    return value


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def as_aware(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value
