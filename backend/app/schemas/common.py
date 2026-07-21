"""
Shared response schemas used across the API.

Keeping these in one place gives every route (health checks, and
later feature endpoints) a consistent response and error shape.
"""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response body for GET /api/v1/health."""

    status: str = Field(..., examples=["ok"])
    service: str = Field(..., examples=["PromptShield API"])


class RootResponse(BaseModel):
    """Response body for the root GET / endpoint."""

    message: str
    version: str
    docs_url: str


class ErrorResponse(BaseModel):
    """Consistent error envelope returned by the global exception handlers."""

    status: str = "error"
    detail: str
