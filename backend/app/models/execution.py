"""
Domain model for an Execution.

An Execution is a single run of a Security Assessment: it walks every
payload attached to the assessment against the target, one at a time,
via a `BrowserService` (see `app/services/browser_service.py`), and
tracks overall progress. See `app/services/execution_service.py` for
the pipeline that populates this record.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

ExecutionStatus = Literal["Queued", "Running", "Completed", "Failed"]


class Execution(BaseModel):
    """Internal record shape stored in the in-memory execution store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    assessment_id: str
    status: ExecutionStatus = "Queued"
    progress: int = Field(default=0, ge=0, le=100)
    total_payloads: int = 0
    completed_payloads: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_payload_name: Optional[str] = None
    logs: List[str] = Field(default_factory=list)
    error: Optional[str] = None