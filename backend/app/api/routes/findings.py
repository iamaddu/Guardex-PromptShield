"""
Findings endpoints.

Findings are generated automatically by the FindingsEngine during an
execution (see `app/services/findings/` and `execution_service.py`) —
there is no client-facing create/update/delete here, only read access.
Data lives in memory only for now — see `app/services/finding_service.py`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_current_user
from app.core.logging import get_logger
from app.schemas.finding import FindingListResponse, FindingRead
from app.services import finding_service
from app.services.finding_service import FindingNotFoundError

logger = get_logger(__name__)

router = APIRouter(prefix="/findings", tags=["Findings"], dependencies=[Depends(get_current_user)])


@router.get(
    "",
    response_model=FindingListResponse,
    summary="List findings",
    description="Returns every security finding generated across all executions.",
)
def get_findings() -> FindingListResponse:
    items = finding_service.list_findings()
    return FindingListResponse(items=items, count=len(items))


@router.get(
    "/{finding_id}",
    response_model=FindingRead,
    summary="Get a finding",
    description="Returns a single finding by id.",
)
def get_finding(finding_id: str) -> FindingRead:
    try:
        return finding_service.get_finding(finding_id)
    except FindingNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc