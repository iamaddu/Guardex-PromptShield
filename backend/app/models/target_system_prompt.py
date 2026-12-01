"""
Domain model for a Target's "Golden Source" — the target's real
system prompt, stored once by whoever configured/owns the target, plus
the business rules auto-extracted from it (see
`app/services/golden_source_service.py::extract_business_rules`).

This is what lets the verdict pipeline catch *contextual* leakage: a
response that never matches any generic "system prompt" keyword
pattern (see `_SYSTEM_PROMPT_LEAK_PATTERNS` in
`rule_based_verdict_engine.py`) but that DOES repeat a specific secret
rule this particular target was told never to reveal (e.g. "$50
manager-approval threshold").

One row per target -- storing a new system prompt for a target
replaces the previous one rather than versioning it (unlike Payload
versioning, a target's system prompt isn't itself under test; only the
latest copy matters for leakage comparison).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List

from pydantic import BaseModel, Field


class TargetSystemPrompt(BaseModel):
    """Internal record shape for a target's stored Golden Source system prompt."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    target_id: str
    prompt_text: str
    extracted_rules: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
