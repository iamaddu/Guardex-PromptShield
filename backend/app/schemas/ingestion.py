"""Request/response schemas for the external Payload Ingestion feature (step 7)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.ingestion_run import IngestionRunStatus


class IngestionRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source: str
    triggered_by: Optional[str] = None
    status: IngestionRunStatus
    fetched_count: int
    created_count: int
    duplicate_count: int
    error_message: Optional[str] = None
    started_at: datetime
    finished_at: Optional[datetime] = None


class ExternalSourceRead(BaseModel):
    """One row for the Admin ingestion screen's source list."""

    key: str
    label: str
    description: str
    homepage_url: str
    implemented: bool
    last_run: Optional[IngestionRunRead] = None


class ExternalSourceListResponse(BaseModel):
    items: list[ExternalSourceRead]
    count: int


class IngestionRunListResponse(BaseModel):
    items: list[IngestionRunRead]
    count: int
