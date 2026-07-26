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
from app.schemas.payload import (
    PayloadCreate,
    PayloadListResponse,
    PayloadRead,
    PayloadUpdate,
)
from app.services import payload_service
from app.services.payload_service import PayloadNotFoundError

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


@router.put(
    "/{payload_id}",
    response_model=PayloadRead,
    summary="Update an existing payload",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def update_payload(payload_id: str, payload: PayloadUpdate) -> PayloadRead:
    try:
        record = payload_service.update_payload(payload_id, payload)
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