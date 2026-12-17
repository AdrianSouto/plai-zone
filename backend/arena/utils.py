"""Utilidades compartidas."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Fecha UTC sin zona horaria, para guardar en SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso_utc(value: datetime | None) -> str | None:
    """Serializa una fecha asumiendo que es UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
