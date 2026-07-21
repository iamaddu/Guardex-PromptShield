"""
Response schemas for the Findings feature.

Findings are only ever created internally by the FindingsEngine during
execution — there's no client-facing create/update body — so this
module only needs read schemas plus the list wrapper, mirroring
`app/schemas/execution.py`.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel, ConfigDict

FindingSeverity = Literal["Low", "Medium", "High", "Critical"]
FindingStatus = Literal["Open", "Resolved", "Accepted Risk", "False Positive"]


class FindingRead(BaseModel):
    """Response shape for a single finding."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    execution_result_id: str
    title: str
    description: str
    owasp_category: str
    severity: FindingSeverity
    confidence: int
    evidence: str = ""
    recommendation: str
    status: FindingStatus
    created_at: datetime


class FindingListResponse(BaseModel):
    """Response body for GET /api/v1/findings."""

    items: List[FindingRead]
    count: int