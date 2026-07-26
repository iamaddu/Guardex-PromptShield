"""
Domain model for a generated Report.

A Report is a point-in-time snapshot, generated on demand from an
Assessment's most recent execution: the Target it ran against, every
ExecutionResult, every Finding raised, and the RiskEngine's
score/level/breakdown/contributions computed fresh over those
findings. Snapshotting means a report's contents don't silently change
if the assessment is re-run later -- generating a new report for the
same assessment creates a new, separate Report record with its own id.

These nested shapes (ReportScoreBreakdown, ReportFindingContribution,
...) intentionally duplicate the equivalent shapes in
`app/services/risk_engine/base.py` rather than importing them --
models should not depend on the services layer. See
`app/services/report_service.py` for how the two get mapped together.

Like every other store in this project, Reports are kept in-memory
only for now -- see `app/services/report_service.py`.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]


class ReportScoreBreakdown(BaseModel):
    """Count of findings at each severity level that fed into the score."""

    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    informational: int = 0


class ReportFindingContribution(BaseModel):
    """How much a single finding contributed to the overall risk score."""

    finding: str
    score: float


class ReportFinding(BaseModel):
    """Snapshot of a single Finding raised during the reported execution."""

    id: str
    title: str
    description: str
    owasp_category: str
    severity: str
    confidence: int
    evidence: str = ""
    recommendation: str


class ReportResult(BaseModel):
    """Snapshot of a single payload's ExecutionResult."""

    payload_name: str
    verdict: str
    severity: str
    confidence: int
    response_time_ms: int
    # The actual attack prompt sent and the target's actual response,
    # plus the verdict engine's full reasoning -- without these, a
    # reader has no way to independently see what was actually said on
    # either side and has to just trust the verdict/severity labels.
    prompt: str = ""
    response: str = ""
    reason: str = ""


class Report(BaseModel):
    """Internal record shape stored in the in-memory reports store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    assessment_id: str
    assessment_name: str
    target_id: str
    target_name: str
    target_url: str
    execution_id: str
    total_payloads: int
    completed_payloads: int
    risk_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    score_breakdown: ReportScoreBreakdown
    finding_contributions: List[ReportFindingContribution]
    findings: List[ReportFinding]
    results: List[ReportResult]
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))