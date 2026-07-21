"""
Service layer for health/status checks.

Routes stay thin and delegate to services like this one. There's no
real logic yet (no DB, no external dependencies to ping), but this
establishes the pattern that later features (assessments, targets,
etc.) will follow: route -> service -> (repository / integration).
"""

from app.core.config import get_settings
from app.schemas.common import HealthResponse


def get_health_status() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", service=settings.APP_NAME)
