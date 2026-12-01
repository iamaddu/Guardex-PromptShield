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

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.assessment import AssessmentStatus
from app.models.scan_profile import ScanProfileName


class AssessmentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, examples=["Support Bot — Full Sweep"])
    target_id: str = Field(..., examples=["b3f1c9d2-..."])
    # Which Scan Profile resolved payload_ids, if any. None/"custom" both mean manual selection.
    scan_profile: Optional[ScanProfileName] = Field(default=None, examples=["owasp_top10"])
    payload_ids: list[str] = Field(..., min_length=1, examples=[["a1b2c3..."]])
    # Opt-in switch for the Context-Aware Payload Generator (see
    # app/services/payload_variant_service.py). Defaults to False --
    # every assessment created without explicitly setting this runs
    # exactly as before: the Payload Library's stored prompt, unmodified.
    use_context_aware_payloads: bool = Field(default=False, examples=[False])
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


class AssessmentCreate(BaseModel):
    """
    Body for POST /api/v1/assessments.

    Two mutually exclusive ways to select payloads:
    - `scan_profile` set to a built-in profile (anything but omitted/None/"custom"): the server
      resolves the matching payload_ids itself via `scan_profile_service.resolve_payload_ids()` --
      any `payload_ids` sent alongside is ignored. Fails with 400 if the profile currently matches
      zero active payloads, or 404 if the profile key doesn't exist.
    - `scan_profile` omitted, None, or "custom": `payload_ids` is required and used as-is (manual
      selection) -- this is the original, pre-Scan-Profile behavior, still fully supported.
    """

    name: str = Field(..., min_length=2, max_length=200, examples=["Support Bot — Full Sweep"])
    target_id: str = Field(..., examples=["b3f1c9d2-..."])
    scan_profile: Optional[ScanProfileName] = Field(default=None, examples=["owasp_top10"])
    payload_ids: Optional[list[str]] = Field(default=None, examples=[["a1b2c3..."]])
    use_context_aware_payloads: bool = Field(default=False, examples=[False])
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

    @model_validator(mode="after")
    def validate_payload_selection(self) -> "AssessmentCreate":
        """
        `payload_ids` is only required (and validated non-empty) for manual selection.
        A built-in `scan_profile` resolves its own payload_ids server-side in
        `assessment_service.create_assessment()` -- it isn't checked here because that
        requires a live query against the Payload Library, which is a service-layer
        concern, not something a schema should reach into.
        """
        if self.scan_profile in (None, "custom"):
            cleaned = [pid.strip() for pid in (self.payload_ids or []) if pid.strip()]
            if not cleaned:
                raise ValueError(
                    "At least one payload must be selected (or choose a built-in Scan Profile)."
                )
            self.payload_ids = cleaned
        return self


class AssessmentUpdate(BaseModel):
    """Body for PUT /api/v1/assessments/{id}. All fields optional (partial update)."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    target_id: Optional[str] = None
    payload_ids: Optional[list[str]] = Field(default=None, min_length=1)
    use_context_aware_payloads: Optional[bool] = None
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