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

AssessmentStatus = Literal["queued", "running", "completed", "failed"]


class Assessment(BaseModel):
    """Internal record shape stored in the in-memory assessment store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    target_id: str
    target_name: str
    payload_ids: list[str] = Field(default_factory=list)
    payload_count: int = 0
    status: AssessmentStatus = "queued"
    risk_score: int | None = None
    findings_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))