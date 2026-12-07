"""Timezone helpers shared by schedule generation and agent tools."""
from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


DEFAULT_TIMEZONE = "UTC"


def normalize_timezone_name(value: str | None) -> str:
    """Return a valid IANA timezone name, falling back safely to UTC."""
    if not isinstance(value, str) or not value or len(value) > 64:
        return DEFAULT_TIMEZONE
    try:
        ZoneInfo(value)
        return value
    except (ZoneInfoNotFoundError, ValueError):
        return DEFAULT_TIMEZONE


def local_now(timezone_name: str = DEFAULT_TIMEZONE) -> datetime:
    return datetime.now(ZoneInfo(normalize_timezone_name(timezone_name)))


def local_today(
    timezone_name: str = DEFAULT_TIMEZONE,
    now: datetime | None = None,
) -> date:
    """Get a calendar date in an IANA timezone.

    An optional aware datetime is accepted to make midnight-boundary behavior
    deterministic in tests. Naive datetimes are rejected to avoid ambiguity.
    """
    zone = ZoneInfo(normalize_timezone_name(timezone_name))
    if now is None:
        return datetime.now(zone).date()
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    return now.astimezone(zone).date()
