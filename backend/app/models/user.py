"""
Domain model for a User.

Deliberately excludes `hashed_password` -- this is the shape used
everywhere *except* inside `auth_service.py`'s password-verification
code path, so a `User` can be safely returned from an API response,
logged, or passed to `require_role()` without ever risking a hash
leak. The hash lives only in `UserORM` (see `app/db/models.py`) and is
read directly from that row inside `auth_service.authenticate_user`.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

UserRole = Literal["Admin", "Analyst", "Viewer"]


class User(BaseModel):
    """Internal record shape for an authenticated account (no password hash)."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    role: UserRole = "Viewer"
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
