"""
Domain model for a Security Assessment.

An Assessment pairs one Target with a set of Payloads to be run
against it. There is no execution engine yet (no Playwright/Selenium,
no OWASP detection, no risk-scoring pipeline) — this is CRUD-only
record-keeping for now, kept in-memory (see
`app/services/assessment_service.py`).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

from app.models.scan_profile import ScanProfileName

AssessmentStatus = Literal["queued", "running", "completed", "failed"]


class Assessment(BaseModel):
    """Internal record shape stored in the in-memory assessment store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    target_id: str
    target_name: str
    payload_ids: list[str] = Field(default_factory=list)
    payload_count: int = 0
    # Which Scan Profile resolved payload_ids at creation time, if any.
    # None means the payloads were chosen manually (the pre-Step-6 behavior).
    scan_profile: ScanProfileName | None = None
    # Opt-in switch for the Context-Aware Payload Generator -- see
    # app/services/payload_variant_service.py. Defaults to False, so
    # every assessment created before this field existed (and every
    # new one that doesn't explicitly opt in) runs exactly as before:
    # the stored Payload Library prompt, unmodified.
    use_context_aware_payloads: bool = False
    status: AssessmentStatus = "queued"
    risk_score: int | None = None
    findings_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))