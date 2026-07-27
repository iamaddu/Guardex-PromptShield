"""
Payload Library endpoints.

Users catalog reusable test-case prompts here so they can later be
selected as ammunition for a security assessment against a Target.
Data lives in memory only for now — see `app/services/payload_service.py`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_current_user, require_role
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.payload import (
    PayloadBulkDeleteRequest,
    PayloadBulkOperationResult,
    PayloadBulkStatusUpdate,
    PayloadCreate,
    PayloadListResponse,
    PayloadRead,
    PayloadUpdate,
)
from app.schemas.payload_version import PayloadVersionListResponse, PayloadVersionRead
from app.services import payload_service
from app.services.payload_service import PayloadNotFoundError, PayloadVersionNotFoundError

logger = get_logger(__name__)

router = APIRouter(prefix="/payloads", tags=["Payload Library"], dependencies=[Depends(get_current_user)])


@router.get(
    "",
    response_model=PayloadListResponse,
    summary="List payloads",
    description="Returns every catalogued payload.",
)
def get_payloads() -> PayloadListResponse:
    items = payload_service.list_payloads()
    return PayloadListResponse(items=items, count=len(items))


@router.post(
    "",
    response_model=PayloadRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new payload",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def create_payload(payload: PayloadCreate) -> PayloadRead:
    record = payload_service.create_payload(payload)
    logger.info("Payload created: %s (%s)", record.id, record.name)
    return record


@router.post(
    "/bulk/status",
    response_model=PayloadBulkOperationResult,
    summary="Bulk update payload status",
    description=(
        "Sets `status` on every listed payload, independently -- ids that no longer exist are "
        "reported in `not_found_ids` rather than failing the whole batch. Same permission level "
        "as a single PUT (Admin or Analyst). This is NOT the pending_approval review gate -- for "
        "reviewing ingested content specifically, use the per-payload approve/reject endpoints "
        "below (Admin only); this endpoint is for ordinary bulk activate/disable."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def bulk_update_payload_status(
    payload: PayloadBulkStatusUpdate, user: User = Depends(get_current_user)
) -> PayloadBulkOperationResult:
    succeeded, not_found = payload_service.bulk_update_status(
        payload.payload_ids, payload.status, changed_by=user.email
    )
    logger.info(
        "Bulk status update to '%s': %s succeeded, %s not found", payload.status, len(succeeded), len(not_found)
    )
    return PayloadBulkOperationResult(
        succeeded_ids=succeeded,
        not_found_ids=not_found,
        succeeded_count=len(succeeded),
        not_found_count=len(not_found),
    )


@router.post(
    "/bulk/delete",
    response_model=PayloadBulkOperationResult,
    summary="Bulk delete payloads",
    description=(
        "Deletes every listed payload independently -- ids that no longer exist are reported "
        "in `not_found_ids` rather than failing the whole batch."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def bulk_delete_payloads(payload: PayloadBulkDeleteRequest) -> PayloadBulkOperationResult:
    succeeded, not_found = payload_service.bulk_delete(payload.payload_ids)
    logger.info("Bulk delete: %s succeeded, %s not found", len(succeeded), len(not_found))
    return PayloadBulkOperationResult(
        succeeded_ids=succeeded,
        not_found_ids=not_found,
        succeeded_count=len(succeeded),
        not_found_count=len(not_found),
    )


@router.put(
    "/{payload_id}",
    response_model=PayloadRead,
    summary="Update an existing payload",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def update_payload(payload_id: str, payload: PayloadUpdate, user: User = Depends(get_current_user)) -> PayloadRead:
    try:
        record = payload_service.update_payload(payload_id, payload, changed_by=user.email)
    except PayloadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Payload updated: %s", record.id)
    return record


@router.delete(
    "/{payload_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a payload",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def delete_payload(payload_id: str) -> None:
    try:
        payload_service.delete_payload(payload_id)
    except PayloadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Payload deleted: %s", payload_id)


@router.post(
    "/{payload_id}/approve",
    response_model=PayloadRead,
    summary="Approve a pending payload",
    description=(
        "Moves a `pending_approval` payload (typically landed there by an ingestion sync -- "
        "see `POST /ingestion/sources/{source}/sync`) to `active`, making it selectable via "
        "Custom Scan and matchable by built-in Scan Profiles. Admin only, since this is the "
        "review gate for unreviewed external content — Analysts can trigger a sync but can't "
        "approve what it found."
    ),
    dependencies=[Depends(require_role("Admin"))],
)
def approve_payload(payload_id: str) -> PayloadRead:
    try:
        record = payload_service.update_payload(payload_id, PayloadUpdate(status="active"))
    except PayloadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Payload approved: %s (%s)", record.id, record.name)
    return record


@router.post(
    "/{payload_id}/reject",
    response_model=PayloadRead,
    summary="Reject a pending payload",
    description=(
        "Moves a `pending_approval` payload to `disabled` rather than deleting it -- keeps "
        "the row (and its `source`/`external_id`) around so a future re-sync recognizes it "
        "was already reviewed and skips it via the dedup key, instead of re-proposing the "
        "same rejected payload on every sync. Admin only."
    ),
    dependencies=[Depends(require_role("Admin"))],
)
def reject_payload(payload_id: str) -> PayloadRead:
    try:
        record = payload_service.update_payload(payload_id, PayloadUpdate(status="disabled"))
    except PayloadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Payload rejected: %s (%s)", record.id, record.name)
    return record


@router.get(
    "/{payload_id}/versions",
    response_model=PayloadVersionListResponse,
    summary="List a payload's version history",
    description=(
        "Snapshots of the payload's content (name/prompt/categories/severity) taken just "
        "before each content-changing edit, most recent first. Metadata-only edits (status, "
        "risk score, tags, notes, ...) don't produce a new version — see PayloadUpdate."
    ),
)
def get_payload_versions(payload_id: str) -> PayloadVersionListResponse:
    try:
        payload_service.get_payload(payload_id)
    except PayloadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    items = payload_service.list_versions(payload_id)
    return PayloadVersionListResponse(items=items, count=len(items))


@router.post(
    "/{payload_id}/versions/{version}/rollback",
    response_model=PayloadRead,
    summary="Roll back to a previous version",
    description=(
        "Restores the payload's content fields to how they looked at `version`. This is an "
        "ordinary edit under the hood, so it creates a NEW version snapshotting the content "
        "being replaced — nothing already recorded is ever deleted, so rolling back is itself "
        "reversible. Same permission level as any other payload edit."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def rollback_payload(payload_id: str, version: int, user: User = Depends(get_current_user)) -> PayloadRead:
    try:
        record = payload_service.rollback_payload(payload_id, version, changed_by=user.email)
    except PayloadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PayloadVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Payload '%s' rolled back to version %s (now v%s)", payload_id, version, record.version)
    return record