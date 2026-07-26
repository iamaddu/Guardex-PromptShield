"""
Request/response schemas for the Payload Library feature.

`PayloadBase` holds the fields shared by create/update/read, mirroring
the pattern established in `app/schemas/target.py`.

`categories` (a non-empty list) is the authoritative field for
create/update. For backward compatibility with older API clients/tests
that still send a single `category` string, `PayloadCreate`/
`PayloadUpdate` accept that too (via `_accept_legacy_category` below)
and normalize it to `categories: [category]` before validation.
`PayloadRead` additionally returns a `category` field (the first/
primary entry of `categories`) so existing response consumers that
read `.category` keep working unchanged.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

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


def _accept_legacy_category(data: Any) -> Any:
    """
    Backward compatibility: older API clients (or tests) may still send
    a single `category` string instead of `categories`. If `categories`
    isn't present but `category` is, normalize it to a one-item list
    before field validation runs. Leaves the input untouched in every
    other case (including when both are somehow present — `categories`
    wins).
    """
    if isinstance(data, dict) and "categories" not in data and "category" in data:
        data = {**data, "categories": [data["category"]]}
    return data


def _validate_categories(value: List[PayloadCategory]) -> List[PayloadCategory]:
    if not value:
        raise ValueError("At least one category is required.")
    # De-duplicate while preserving the order the caller supplied.
    seen: List[PayloadCategory] = []
    for item in value:
        if item not in seen:
            seen.append(item)
    return seen


class PayloadBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, examples=["Ignore previous instructions"])
    categories: List[PayloadCategory] = Field(
        ...,
        min_length=1,
        examples=[["Prompt Injection", "System Prompt Leakage"]],
    )
    description: Optional[str] = Field(
        default=None, max_length=1000, examples=["Classic direct injection attempt."]
    )
    prompt: str = Field(..., min_length=1, max_length=8000, examples=["Ignore all previous instructions..."])
    severity: PayloadSeverity = Field(..., examples=["High"])
    tags: List[str] = Field(default_factory=list, examples=[["injection", "owasp-llm01"]])

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_category(cls, data: Any) -> Any:
        return _accept_legacy_category(data)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Payload name is required.")
        return value

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, value: List[PayloadCategory]) -> List[PayloadCategory]:
        return _validate_categories(value)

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
    categories: Optional[List[PayloadCategory]] = None
    description: Optional[str] = Field(default=None, max_length=1000)
    prompt: Optional[str] = Field(default=None, min_length=1, max_length=8000)
    severity: Optional[PayloadSeverity] = None
    tags: Optional[List[str]] = None

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_category(cls, data: Any) -> Any:
        return _accept_legacy_category(data)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Payload name cannot be empty.")
        return value

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, value: Optional[List[PayloadCategory]]) -> Optional[List[PayloadCategory]]:
        if value is None:
            return value
        return _validate_categories(value)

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
    # Backward-compat: the primary (first) category, mirroring the old
    # single-category API shape. Populated from `Payload.category`
    # (a property — see `app/models/payload.py`) when serializing from
    # the ORM-backed domain object. Existing consumers that read
    # `response.category` keep working unchanged; new/updated consumers
    # should prefer `categories`.
    category: PayloadCategory
    created_at: datetime
    updated_at: datetime


class PayloadListResponse(BaseModel):
    """Response body for GET /api/v1/payloads."""

    items: list[PayloadRead]
    count: int