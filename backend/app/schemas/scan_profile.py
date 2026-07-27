"""
Response schemas for the Scan Profiles endpoint.

Scan Profiles have no create/update surface of their own -- they're a
fixed, code-defined set of selection rules over the Payload Library
(see `app/services/scan_profile_service.py` and
`app/models/scan_profile.py`), not a persisted resource. This module
only shapes the read side: what the frontend's Scan Profile dropdown
gets back.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.scan_profile import ScanProfileName


class ScanProfileRead(BaseModel):
    """One scan profile's metadata, including a live match count."""

    key: ScanProfileName
    label: str
    description: str
    payload_count: int = Field(
        ...,
        description=(
            "How many currently-active payloads this profile resolves to right now. "
            "For 'custom', this is the total count of active payloads in the library "
            "(informational only -- 'custom' is manually selected, not auto-matched)."
        ),
    )


class ScanProfileListResponse(BaseModel):
    """Response body for GET /api/v1/scan-profiles."""

    items: list[ScanProfileRead]
    count: int