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

# Tri-state rather than a plain bool: a payload downloaded by the future
# Payload Update Service (see project step 7) lands as "pending_approval"
# and must be explicitly Approved by an admin before it can run — a
# boolean active/inactive flag can't represent that third state without
# a later migration, so this is modeled as the full set from the start.
PayloadStatus = Literal["active", "disabled", "pending_approval"]


class Payload(BaseModel):
    """Internal record shape stored in the in-memory payload store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    categories: list[PayloadCategory] = Field(min_length=1)
    description: str | None = None
    prompt: str
    severity: PayloadSeverity
    tags: list[str] = Field(default_factory=list)
    # Whether this payload is included when a built-in Scan Profile
    # (see app/services/scan_profile_service.py) resolves its matching
    # payload list. Only "active" payloads are matched by built-in
    # profiles; "disabled" and "pending_approval" are both excluded but
    # remain selectable via Custom Scan. Defaults to "active" so every
    # pre-existing payload behaves exactly as it did when this was a
    # plain `enabled: bool` defaulting to True.
    status: PayloadStatus = "active"
    # 0-100 manual risk rating, independent of `severity` (severity is
    # this payload's own attack severity; risk_score is this
    # organization's own prioritization of it — the two often track
    # together but aren't required to).
    risk_score: int | None = Field(default=None, ge=0, le=100)
    # Free-form OWASP LLM Top 10 identifier, e.g. "LLM01". Kept separate
    # from `categories`/`tags` (rather than continuing to encode it as
    # an `owasp-llmXX` tag) so it can be searched/filtered as its own
    # field instead of parsed out of free-form tag strings.
    owasp_mapping: str | None = None
    # Where this payload came from — "Manual" for one written directly
    # in the Payload Library, or an external source name (e.g. "OWASP",
    # "PayloadsAllTheThings") once step 7's Payload Update Service is
    # built.
    source: str | None = "Manual"
    # The id of this payload *within* `source` (e.g. a GitHub file path
    # for "PayloadsAllTheThings"). None for anything manually authored.
    # Combined with `source`, this is the primary dedup key the Payload
    # Update Service (step 7) uses to recognize "I've already ingested
    # this one" on a re-sync, instead of re-matching by prompt text
    # every time (which would miss a payload whose upstream wording
    # changed slightly). See `app/services/payload_ingestion_service.py`.
    external_id: str | None = None
    author: str | None = None
    # Bumped by the (future) Payload Update Service whenever an existing
    # payload's metadata is refreshed from its source rather than
    # duplicated (see project step 8). Starts at 1 for every payload
    # created here.
    version: int = 1
    notes: str | None = None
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