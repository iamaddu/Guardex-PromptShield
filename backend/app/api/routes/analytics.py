from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.analytics import AnalyticsResponse
from app.services.analytics_service import build_analytics


router = APIRouter(prefix="/analytics", tags=["Analytics"], dependencies=[Depends(get_current_user)])


@router.get(
    "",
    response_model=AnalyticsResponse,
    summary="Get aggregated analytics",
    description="Returns execution, finding, target, and payload usage analytics in one response.",
)
def get_analytics() -> AnalyticsResponse:
    return build_analytics()