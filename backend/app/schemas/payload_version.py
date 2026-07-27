"""Request/response schemas for Payload versioning/history (step 8)."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.payload import PayloadCategory, PayloadSeverity


class PayloadVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    payload_id: str
    version: int
    name: str
    categories: List[PayloadCategory]
    description: Optional[str] = None
    prompt: str
    severity: PayloadSeverity
    changed_by: Optional[str] = None
    changed_at: datetime


class PayloadVersionListResponse(BaseModel):
    items: list[PayloadVersionRead]
    count: int
