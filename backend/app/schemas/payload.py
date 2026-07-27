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
PayloadStatus = Literal["active", "disabled", "pending_approval"]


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
    status: PayloadStatus = Field(
        default="active",
        examples=["active"],
        description=(
            "'active' payloads are matched by built-in Scan Profiles. 'disabled' and "
            "'pending_approval' are both excluded from built-in profiles but remain "
            "selectable via Custom Scan."
        ),
    )
    risk_score: Optional[int] = Field(
        default=None, ge=0, le=100, examples=[75], description="0-100 manual risk rating."
    )
    owasp_mapping: Optional[str] = Field(
        default=None, max_length=50, examples=["LLM01"]
    )
    source: Optional[str] = Field(default="Manual", max_length=200, examples=["Manual"])
    author: Optional[str] = Field(default=None, max_length=200)
    version: int = Field(default=1, ge=1, examples=[1])
    notes: Optional[str] = Field(default=None, max_length=2000)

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
    status: Optional[PayloadStatus] = None
    risk_score: Optional[int] = Field(default=None, ge=0, le=100)
    owasp_mapping: Optional[str] = Field(default=None, max_length=50)
    source: Optional[str] = Field(default=None, max_length=200)
    author: Optional[str] = Field(default=None, max_length=200)
    # Deliberately NOT settable here (unlike PayloadCreate, kept for
    # backward compat on initial creation): as of step 8, `version` is
    # entirely system-managed -- it's bumped by update_payload() itself
    # whenever a content field changes, and restored to a prior value
    # only via POST /payloads/{id}/versions/{version}/rollback. A
    # client-supplied `version` here would silently fight that logic.
    notes: Optional[str] = Field(default=None, max_length=2000)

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
    # The id of this payload within `source`, e.g. a GitHub file path.
    # None for anything manually authored (source="Manual") -- only set
    # for payloads created by the Payload Update Service (step 7).
    external_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PayloadListResponse(BaseModel):
    """Response body for GET /api/v1/payloads."""

    items: list[PayloadRead]
    count: int


def _clean_id_list(value: list[str]) -> list[str]:
    cleaned = [v.strip() for v in value if v.strip()]
    if not cleaned:
        raise ValueError("At least one payload id is required.")
    # De-duplicate while preserving order, so a UI double-submit or a
    # multi-select that re-includes an id doesn't count it twice in
    # succeeded_count/not_found_count.
    seen: set[str] = set()
    deduped: list[str] = []
    for item in cleaned:
        if item not in seen:
            seen.add(item)
            deduped.append(item)
    return deduped


class PayloadBulkStatusUpdate(BaseModel):
    """Body for POST /api/v1/payloads/bulk/status."""

    payload_ids: list[str] = Field(..., min_length=1, examples=[["a1b2c3...", "d4e5f6..."]])
    status: PayloadStatus = Field(..., examples=["active"])

    @field_validator("payload_ids")
    @classmethod
    def validate_payload_ids(cls, value: list[str]) -> list[str]:
        return _clean_id_list(value)


class PayloadBulkDeleteRequest(BaseModel):
    """Body for POST /api/v1/payloads/bulk/delete."""

    payload_ids: list[str] = Field(..., min_length=1, examples=[["a1b2c3...", "d4e5f6..."]])

    @field_validator("payload_ids")
    @classmethod
    def validate_payload_ids(cls, value: list[str]) -> list[str]:
        return _clean_id_list(value)


class PayloadBulkOperationResult(BaseModel):
    """
    Response for both bulk endpoints. A bulk action never fails outright
    over one bad id -- every id is applied independently, and anything
    that didn't exist (e.g. deleted by someone else moments earlier)
    is reported here rather than 404ing the whole batch.
    """

    succeeded_ids: list[str]
    not_found_ids: list[str]
    succeeded_count: int
    not_found_count: int