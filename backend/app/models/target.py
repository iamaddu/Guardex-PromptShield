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
    chatbot_url: str
    auth_required: bool = False
    status: TargetStatus = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
