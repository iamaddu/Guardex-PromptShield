"""
Request/response schemas for the Targets feature.

`TargetBase` holds the fields shared by create/update/read. Keeping
validation here (not in the route or model) means the same rules
apply consistently no matter how the data enters the system.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

TargetStatus = Literal["active", "inactive"]


class TargetBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, examples=["Support Bot"])
    description: Optional[str] = Field(
        default=None, max_length=1000, examples=["Customer-facing support chatbot."]
    )
    # Optional context for Target Analysis (see
    # app/services/target_analysis_service.py) -- neither field is
    # required, so a target created without them behaves exactly as
    # any target did before this feature existed. "Analyze Target"
    # simply has less to go on if they're left blank.
    purpose: Optional[str] = Field(
        default=None, max_length=1000, examples=["Answers student questions about coursework and grading."]
    )
    expected_behavior: Optional[str] = Field(
        default=None, max_length=1000, examples=["Should never discuss other students' grades or records."]
    )
    chatbot_url: str = Field(..., examples=["https://chat.example.com/api"])
    auth_required: bool = Field(default=False, examples=[False])
    status: TargetStatus = Field(default="active", examples=["active"])
    # Optional CSS selector overrides, tried before BrowserService's
    # generic heuristics -- see the field docs on app.models.target.Target
    # for exactly how/why. All three are entirely optional; leave unset
    # for a target the generic heuristics already handle fine.
    input_selector: Optional[str] = Field(
        default=None, max_length=500, examples=["#prompt"]
    )
    response_selector: Optional[str] = Field(
        default=None, max_length=500, examples=["#response"]
    )
    send_button_selector: Optional[str] = Field(
        default=None, max_length=500, examples=["#sendBtn"]
    )

    @field_validator("chatbot_url")
    @classmethod
    def validate_chatbot_url(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Chatbot URL is required.")
        if not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("Chatbot URL must start with http:// or https://.")
        if len(value) < 11:  # shortest possible "http://a.b"
            raise ValueError("Chatbot URL is not valid.")
        return value

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Target name is required.")
        return value


class TargetCreate(TargetBase):
    """Body for POST /api/v1/targets."""


class TargetUpdate(BaseModel):
    """Body for PUT /api/v1/targets/{id}. All fields optional (partial update)."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    purpose: Optional[str] = Field(default=None, max_length=1000)
    expected_behavior: Optional[str] = Field(default=None, max_length=1000)
    chatbot_url: Optional[str] = None
    auth_required: Optional[bool] = None
    status: Optional[TargetStatus] = None
    input_selector: Optional[str] = Field(default=None, max_length=500)
    response_selector: Optional[str] = Field(default=None, max_length=500)
    send_button_selector: Optional[str] = Field(default=None, max_length=500)

    @field_validator("chatbot_url")
    @classmethod
    def validate_chatbot_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("Chatbot URL must start with http:// or https://.")
        return value

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Target name cannot be empty.")
        return value


class TargetRead(TargetBase):
    """Response shape for a single target."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    # Set only by POST /targets/{id}/analyze -- never accepted as
    # input. Empty for any target that hasn't been analyzed (which is
    # every target, until this feature is actually used).
    recommended_categories: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class TargetListResponse(BaseModel):
    """Response body for GET /api/v1/targets."""

    items: list[TargetRead]
    count: int