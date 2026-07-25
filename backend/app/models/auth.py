"""Request/response schemas for authentication."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


def _validate_email(value: str) -> str:
    value = value.strip().lower()
    if "@" not in value or "." not in value.split("@")[-1]:
        raise ValueError("Enter a valid email address.")
    return value


class RegisterRequest(BaseModel):
    email: str = Field(..., examples=["you@example.com"])
    full_name: str = Field(..., min_length=2, max_length=200, examples=["Ada Lovelace"])
    password: str = Field(..., min_length=8, max_length=128, examples=["a-strong-password"])

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _validate_email(value)


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _validate_email(value)


class UserRead(BaseModel):
    id: str
    email: str
    full_name: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead