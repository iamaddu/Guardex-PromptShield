"""
Domain model for a Target.

A Target is a registered AI chatbot / LLM endpoint that will later be
used as the subject of a security assessment. For now, targets are
kept in-memory only (see `app/services/target_service.py`) — there is
no database yet.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

TargetStatus = Literal["active", "inactive"]


class Target(BaseModel):
    """Internal record shape stored in the in-memory target store."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str | None = None
    # Optional context used by Target Analysis (see
    # `app/services/target_analysis_service.py`) to recommend which
    # OWASP LLM Top 10 categories are most relevant for this chatbot.
    # Both are entirely optional and have no effect unless "Analyze
    # Target" is actually run -- a target left with these unset
    # behaves exactly as it did before these fields existed.
    purpose: str | None = None
    expected_behavior: str | None = None
    chatbot_url: str
    auth_required: bool = False
    status: TargetStatus = "active"
    # Set only via POST /targets/{id}/analyze (see target_analysis_service.py)
    # -- never accepted through TargetCreate/TargetUpdate, so a normal
    # create/edit can't touch it. Empty list means "not analyzed yet",
    # identical to every target that existed before this feature.
    recommended_categories: list[str] = Field(default_factory=list)
    # Optional CSS selector overrides for this specific target's chat
    # UI, used by BrowserService instead of its generic heuristics (see
    # `_INPUT_SELECTORS` / `_RESPONSE_CONTAINER_SELECTORS` /
    # `_SEND_BUTTON_SELECTORS` in browser_service.py) when the generic
    # ones don't match this target's markup. Each one is tried FIRST,
    # falling back to the normal generic heuristic if it doesn't
    # resolve -- so leaving these unset (the default for every existing
    # Target) reproduces the exact same behavior as before these fields
    # existed, and a wrong override degrades to "as if unset" rather
    # than hard-failing the whole run.
    input_selector: str | None = None
    response_selector: str | None = None
    send_button_selector: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))