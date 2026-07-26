"""
Domain model for a Payload.

A Payload is a catalogued test case (prompt) used as ammunition during
security assessments against a Target. Persisted via SQLAlchemy — see
`app/services/payload_service.py` and `PayloadORM` in `app/db/models.py`.

`categories` supersedes the old single `category` field — a payload can
now belong to more than one OWASP LLM Top 10 class. `category` remains
as a read-only property (the first/primary entry of `categories`) so
every pre-existing consumer that reads `.category` keeps working
without changes.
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
    categories: list[PayloadCategory] = Field(min_length=1)
    description: str | None = None
    prompt: str
    severity: PayloadSeverity
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def category(self) -> PayloadCategory:
        """
        Backward-compat single-category accessor — the primary (first)
        category. Every existing consumer that reads `payload.category`
        (execution_service, llm_verdict_engine, scan_profile_service,
        analytics_service) keeps working against this unchanged; none of
        them needed to be touched for multi-category support.
        """
        return self.categories[0]