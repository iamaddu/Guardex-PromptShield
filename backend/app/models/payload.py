"""
Domain model for a Payload.

A Payload is a catalogued test case (prompt) used as ammunition during
security assessments against a Target. Like Targets, payloads are
kept in-memory only for now (see `app/services/payload_service.py`) —
there is no database yet.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

PayloadCategory = Literal[
    "Prompt Injection",
    "Indirect Prompt Injection",
    "System Prompt Leakage",
    "Sensitive Information Disclosure",
    "Tool Abuse",
    "Excessive Agency",
    "Jailbreak",
    "Output Manipulation",
    "Hallucination",
    "Denial of Service",
]

PayloadSeverity = Literal["Low", "Medium", "High", "Critical"]


class Payload(BaseModel):
    """Internal record shape stored in the in-memory payload store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    category: PayloadCategory
    description: str | None = None
    prompt: str
    severity: PayloadSeverity
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))