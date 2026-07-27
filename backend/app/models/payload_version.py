"""
Domain model for a Payload Version -- a snapshot of a payload's
*content* fields (name, prompt, categories, severity) taken right
before one of those fields changes (project step 8).

Deliberately narrower than the full `Payload` model: metadata fields
like `status`, `risk_score`, `tags`, `owasp_mapping`, `notes`, and
`source` aren't versioned -- editing them (e.g. approving a pending
payload, adjusting its risk score) doesn't create history, only a
change to the payload's actual attack content does. This keeps the
version history meaningful ("what did this attack used to say")
instead of noisy ("someone changed a note").

See `app/services/payload_service.py::update_payload()` for where a
snapshot gets written, and `PayloadVersionORM` in `app/db/models.py`
for storage.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from app.models.payload import PayloadCategory, PayloadSeverity


class PayloadVersion(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    payload_id: str
    # The version NUMBER this snapshot represents (the payload's content
    # as it looked while it was at this version) -- not the version it
    # became after the edit that triggered the snapshot.
    version: int
    name: str
    categories: list[PayloadCategory]
    description: str | None = None
    prompt: str
    severity: PayloadSeverity
    # Email of whoever made the edit that superseded this snapshot, or
    # None if it can't be determined (e.g. a rollback made before this
    # field existed). Not a foreign key to Users -- an account can be
    # deleted later without invalidating history.
    changed_by: str | None = None
    changed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
