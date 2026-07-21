"""Health check endpoint."""

from fastapi import APIRouter

from app.schemas.common import HealthResponse
from app.services.health_service import get_health_status

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Returns basic liveness status for the API.",
)
def health_check() -> HealthResponse:
    return get_health_status()
