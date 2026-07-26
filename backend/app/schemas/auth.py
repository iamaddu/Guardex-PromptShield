"""
Request/response schemas for authentication and user management.

Mirrors the pattern used by every other feature (see e.g.
`app/schemas/target.py`): validation lives here, not in the route or
the model.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.user import UserRole

_PASSWORD_MIN_LENGTH = 10


def _validate_email(value: str) -> str:
    value = value.strip().lower()
    if not value or "@" not in value or value.startswith("@") or value.endswith("@"):
        raise ValueError("A valid email address is required.")
    local, _, domain = value.partition("@")
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        raise ValueError("A valid email address is required.")
    return value


def _validate_password_strength(value: str) -> str:
    if len(value) < _PASSWORD_MIN_LENGTH:
        raise ValueError(f"Password must be at least {_PASSWORD_MIN_LENGTH} characters long.")
    if value.strip() != value or not value:
        raise ValueError("Password cannot be empty or padded with whitespace.")
    return value


class LoginRequest(BaseModel):
    """Body for POST /api/v1/auth/login."""

    email: str
    password: str = Field(..., min_length=1)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _validate_email(value)


class UserCreate(BaseModel):
    """Body for POST /api/v1/users (Admin only)."""

    email: str
    password: str
    role: UserRole = "Viewer"

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _validate_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password_strength(value)


class UserUpdate(BaseModel):
    """Body for PATCH /api/v1/users/{id} (Admin only). All fields optional."""

    role: UserRole | None = None
    is_active: bool | None = None


class ChangePasswordRequest(BaseModel):
    """Body for POST /api/v1/auth/change-password (any authenticated user, for their own account)."""

    current_password: str = Field(..., min_length=1)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return _validate_password_strength(value)


class UserRead(BaseModel):
    """Response shape for a single user -- never includes the password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserListResponse(BaseModel):
    """Response body for GET /api/v1/users."""

    items: list[UserRead]
    count: int
