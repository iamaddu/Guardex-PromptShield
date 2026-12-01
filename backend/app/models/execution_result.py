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
    # The payload's declared attack category (e.g. "Jailbreak",
    # "System Prompt Leakage") -- what was *attempted*, not necessarily
    # what was *confirmed* in the response. Used by the FindingsEngine
    # as a fallback signal when `reason` doesn't parse to a specific
    # detection label (e.g. LLMVerdictEngine's "engines disagree"
    # reason format), so a finding doesn't lose all context about what
    # was actually being tested. Defaults to "" for any existing caller
    # that doesn't set it.
    category: str = ""
    # See ExecutionResultORM.prompt_used -- set only when the
    # Context-Aware Payload Generator actually rewrote this payload's
    # prompt for this run. None means the Payload Library's stored
    # template was sent unchanged (the default, and the only
    # possibility before this field existed).
    prompt_used: str | None = None