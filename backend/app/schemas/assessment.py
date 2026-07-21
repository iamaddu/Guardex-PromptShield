"""
Request/response schemas for the Security Assessments feature.

`target_name` and `payload_count` are derived/denormalized fields —
they're computed by the service layer from `target_id`/`payload_ids`
(by looking up the Target and Payload stores) and are never accepted
as client input.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.assessment import AssessmentStatus


class AssessmentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, examples=["Support Bot — Full Sweep"])
    target_id: str = Field(..., examples=["b3f1c9d2-..."])
    payload_ids: list[str] = Field(..., min_length=1, examples=[["a1b2c3..."]])
    status: AssessmentStatus = Field(default="queued", examples=["queued"])
    risk_score: Optional[int] = Field(default=None, ge=0, le=100, examples=[72])
    findings_count: int = Field(default=0, ge=0, examples=[3])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Assessment name is required.")
        return value

    @field_validator("target_id")
    @classmethod
    def validate_target_id(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A target must be selected.")
        return value

    @field_validator("payload_ids")
    @classmethod
    def validate_payload_ids(cls, value: list[str]) -> list[str]:
        cleaned = [pid.strip() for pid in value if pid.strip()]
        if not cleaned:
            raise ValueError("At least one payload must be selected.")
        return cleaned


class AssessmentCreate(AssessmentBase):
    """Body for POST /api/v1/assessments."""


class AssessmentUpdate(BaseModel):
    """Body for PUT /api/v1/assessments/{id}. All fields optional (partial update)."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    target_id: Optional[str] = None
    payload_ids: Optional[list[str]] = Field(default=None, min_length=1)
    status: Optional[AssessmentStatus] = None
    risk_score: Optional[int] = Field(default=None, ge=0, le=100)
    findings_count: Optional[int] = Field(default=None, ge=0)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Assessment name cannot be empty.")
        return value

    @field_validator("target_id")
    @classmethod
    def validate_target_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("A target must be selected.")
        return value

    @field_validator("payload_ids")
    @classmethod
    def validate_payload_ids(cls, value: Optional[list[str]]) -> Optional[list[str]]:
        if value is None:
            return value
        cleaned = [pid.strip() for pid in value if pid.strip()]
        if not cleaned:
            raise ValueError("At least one payload must be selected.")
        return cleaned


class AssessmentRead(AssessmentBase):
    """Response shape for a single assessment."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    target_name: str
    payload_count: int
    created_at: datetime
    updated_at: datetime


class AssessmentListResponse(BaseModel):
    """Response body for GET /api/v1/assessments."""

    items: list[AssessmentRead]
    count: int