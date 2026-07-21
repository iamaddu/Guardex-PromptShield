"""
Domain model for a Finding.

A Finding is a security issue automatically raised by the
FindingsEngine (see `app/services/findings/`) from a single
ExecutionResult that scored FAIL or WARNING. PASS results never
produce a Finding. Like every other store in this project, Findings
are kept in-memory only for now — see `app/services/finding_service.py`.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

FindingSeverity = Literal["Low", "Medium", "High", "Critical"]
FindingStatus = Literal["Open", "Resolved", "Accepted Risk", "False Positive"]


class Finding(BaseModel):
    """Internal record shape stored in the in-memory findings store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    execution_result_id: str
    title: str
    description: str
    owasp_category: str
    severity: FindingSeverity
    confidence: int = Field(default=0, ge=0, le=100)
    evidence: str = ""
    recommendation: str
    status: FindingStatus = "Open"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))