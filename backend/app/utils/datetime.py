"""Small, dependency-free datetime helpers used across the app."""

from datetime import datetime, timezone


def utc_now_iso() -> str:
    """Current UTC time as an ISO-8601 string, e.g. for logs or payload IDs."""
    return datetime.now(timezone.utc).isoformat()
