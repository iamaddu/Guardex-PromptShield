"""
Domain model for an Ingestion Run -- one execution of an on-demand
sync against an external payload source (project step 7).

Persisted via `IngestionRunORM` (see `app/db/models.py`) purely as an
audit trail for the Admin ingestion screen ("last synced 2 hours ago,
14 fetched / 3 new / 11 duplicates"). Nothing else in the system reads
from it -- payloads created by a run stand on their own once written.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

IngestionRunStatus = Literal["running", "success", "failed"]


class IngestionRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str
    triggered_by: str | None = None
    status: IngestionRunStatus = "running"
    fetched_count: int = 0
    created_count: int = 0
    duplicate_count: int = 0
    error_message: str | None = None
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = None
