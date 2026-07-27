"""
External Payload Ingestion endpoints (project step 7).

Sync is on-demand only: an Admin/Analyst hits `POST .../sync` and gets
the resulting run back immediately (no background job, no polling).
Reviewing what a sync produced is just the existing Payload Library
with `status=pending_approval` (see `GET /payloads`) plus the
`approve`/`reject` actions below -- there's no separate "review"
resource.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user, require_role
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.ingestion import (
    ExternalSourceListResponse,
    ExternalSourceRead,
    IngestionRunListResponse,
    IngestionRunRead,
)
from app.services import payload_ingestion_service
from app.services.payload_ingestion_service import SourceNotImplementedError, UnknownSourceError

logger = get_logger(__name__)

router = APIRouter(prefix="/ingestion", tags=["Payload Ingestion"], dependencies=[Depends(get_current_user)])


@router.get(
    "/sources",
    response_model=ExternalSourceListResponse,
    summary="List external payload sources",
    description="Every source on the roadmap, each with its most recent sync run if it has one.",
)
def get_sources() -> ExternalSourceListResponse:
    items = payload_ingestion_service.list_sources()
    return ExternalSourceListResponse(items=items, count=len(items))


@router.get(
    "/runs",
    response_model=IngestionRunListResponse,
    summary="List past ingestion runs",
    description="Sync history, most recent first. Optionally filtered to a single source.",
)
def get_runs(source: str | None = None) -> IngestionRunListResponse:
    items = payload_ingestion_service.list_runs(source=source)
    return IngestionRunListResponse(items=items, count=len(items))


@router.post(
    "/sources/{source}/sync",
    response_model=IngestionRunRead,
    summary="Sync an external source now",
    description=(
        "Fetches the source's current payloads, skips anything already ingested "
        "(exact source+external_id match, then a fuzzy text match as a fallback), "
        "and lands every new one as `pending_approval` in the Payload Library."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def sync_source(source: str, user: User = Depends(get_current_user)) -> IngestionRunRead:
    try:
        run = payload_ingestion_service.sync_source(source, triggered_by=user.email)
    except UnknownSourceError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SourceNotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc
    logger.info(
        "Ingestion sync '%s': %s fetched, %s created, %s duplicates (status=%s)",
        source,
        run.fetched_count,
        run.created_count,
        run.duplicate_count,
        run.status,
    )
    return run
