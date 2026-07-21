"""
Domain model for a single ExecutionResult.

One ExecutionResult is produced per payload tested during an
Execution: the prompt/response pair, whether the browser round-trip
succeeded, how long it took, when it happened, and the verdict a
`VerdictEngine` (see `app/services/verdict_engine/`) produced from
analyzing the response — verdict, confidence, reason, and evidence.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

Verdict = Literal["PASS", "FAIL", "WARNING"]
ResultSeverity = Literal["Low", "Medium", "High", "Critical"]
ResultStatus = Literal["Success", "Error"]


class ExecutionResult(BaseModel):
    """Internal record shape stored in the in-memory execution results store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    execution_id: str
    payload_id: str
    payload_name: str
    response: str
    verdict: Verdict
    severity: ResultSeverity
    response_time_ms: int
    status: ResultStatus = "Success"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    confidence: int = Field(default=0, ge=0, le=100)
    reason: str = ""
    evidence: str = ""