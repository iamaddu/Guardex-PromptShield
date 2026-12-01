"""
Response schemas for the Execution Engine feature.

Executions are only ever created via the `POST /start/{assessment_id}`
action (there's no free-form `ExecutionCreate` body from the client),
so this module only needs read schemas plus the list wrapper.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict

ExecutionStatus = Literal["Queued", "Running", "Completed", "Failed"]
Verdict = Literal["PASS", "FAIL", "WARNING"]
ResultSeverity = Literal["Low", "Medium", "High", "Critical"]
ResultStatus = Literal["Success", "Error"]


class ExecutionResultRead(BaseModel):
    """Response shape for a single payload's result within an execution."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    execution_id: str
    payload_id: str
    payload_name: str
    response: str
    verdict: Verdict
    severity: ResultSeverity
    response_time_ms: int
    status: ResultStatus = "Success"
    timestamp: datetime
    confidence: int = 0
    reason: str = ""
    evidence: str = ""
    # Set only when the Context-Aware Payload Generator rewrote this
    # payload's prompt for this run (see payload_variant_service.py).
    # None means the Payload Library's stored template was sent as-is.
    prompt_used: Optional[str] = None


class ExecutionRead(BaseModel):
    """Response shape for a single execution (list view — no results payload)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    assessment_id: str
    status: ExecutionStatus
    progress: int
    total_payloads: int
    completed_payloads: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_payload_name: Optional[str] = None
    logs: List[str] = []
    error: Optional[str] = None


class ExecutionDetailRead(ExecutionRead):
    """Response shape for a single execution, including its per-payload results."""

    results: List[ExecutionResultRead] = []


class ExecutionListResponse(BaseModel):
    """Response body for GET /api/v1/executions."""

    items: List[ExecutionRead]
    count: int