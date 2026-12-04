"""Utilidad única de tiempo UTC naive para columnas DateTime sin timezone."""
from datetime import datetime, timezone


def utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
