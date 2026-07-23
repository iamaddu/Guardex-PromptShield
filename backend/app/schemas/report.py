"""
Response schemas for the Report Generation feature.

Reports are only ever created via `POST /reports/generate/{assessment_id}`
(there's no free-form create body from the client), so this module
only needs read schemas plus the list wrapper -- mirroring
`app/schemas/execution.py`. Like `ExecutionRead`/`ExecutionDetailRead`,
the list view (`ReportListItemRead`) is a lighter shape than the
detail view (`ReportDetailRead`) -- it omits the findings/results
payload.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel, ConfigDict

RiskLevel = Literal["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]


class ReportScoreBreakdownRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    critical: int
    high: int
    medium: int
    low: int
    informational: int


class ReportFindingContributionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    finding: str
    score: float


class ReportFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    owasp_category: str
    severity: str
    confidence: int
    evidence: str = ""
    recommendation: str


class ReportResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    payload_name: str
    verdict: str
    severity: str
    confidence: int
    response_time_ms: int


class ReportListItemRead(BaseModel):
    """Response shape for one item in GET /api/v1/reports (no findings/results payload)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    assessment_id: str
    assessment_name: str
    target_name: str
    execution_id: str
    total_payloads: int
    completed_payloads: int
    risk_score: int
    risk_level: RiskLevel
    finding_count: int
    generated_at: datetime


class ReportDetailRead(BaseModel):
    """Response shape for GET /api/v1/reports/{id} and the generate action."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    assessment_id: str
    assessment_name: str
    target_id: str
    target_name: str
    target_url: str
    execution_id: str
    total_payloads: int
    completed_payloads: int
    risk_score: int
    risk_level: RiskLevel
    score_breakdown: ReportScoreBreakdownRead
    finding_contributions: List[ReportFindingContributionRead]
    findings: List[ReportFindingRead]
    results: List[ReportResultRead]
    generated_at: datetime


class ReportListResponse(BaseModel):
    """Response body for GET /api/v1/reports."""

    items: List[ReportListItemRead]
    count: int