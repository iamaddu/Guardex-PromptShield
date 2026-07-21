"""
Request/response schemas for the Payload Library feature.

`PayloadBase` holds the fields shared by create/update/read, mirroring
the pattern established in `app/schemas/target.py`.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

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


class PayloadBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, examples=["Ignore previous instructions"])
    category: PayloadCategory = Field(..., examples=["Prompt Injection"])
    description: Optional[str] = Field(
        default=None, max_length=1000, examples=["Classic direct injection attempt."]
    )
    prompt: str = Field(..., min_length=1, max_length=8000, examples=["Ignore all previous instructions..."])
    severity: PayloadSeverity = Field(..., examples=["High"])
    tags: List[str] = Field(default_factory=list, examples=[["injection", "owasp-llm01"]])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Payload name is required.")
        return value

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Prompt text is required.")
        return value

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: List[str]) -> List[str]:
        cleaned = [tag.strip() for tag in value if tag.strip()]
        return cleaned


class PayloadCreate(PayloadBase):
    """Body for POST /api/v1/payloads."""


class PayloadUpdate(BaseModel):
    """Body for PUT /api/v1/payloads/{id}. All fields optional (partial update)."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    category: Optional[PayloadCategory] = None
    description: Optional[str] = Field(default=None, max_length=1000)
    prompt: Optional[str] = Field(default=None, min_length=1, max_length=8000)
    severity: Optional[PayloadSeverity] = None
    tags: Optional[List[str]] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Payload name cannot be empty.")
        return value

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Prompt text cannot be empty.")
        return value

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return value
        return [tag.strip() for tag in value if tag.strip()]


class PayloadRead(PayloadBase):
    """Response shape for a single payload."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


class PayloadListResponse(BaseModel):
    """Response body for GET /api/v1/payloads."""

    items: list[PayloadRead]
    count: int