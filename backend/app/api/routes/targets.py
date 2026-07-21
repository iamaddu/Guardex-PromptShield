"""
Target Management endpoints.

Users register the AI chatbots/endpoints here so they can later be
selected as the subject of a security assessment. Data lives in
memory only for now — see `app/services/target_service.py`.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.logging import get_logger
from app.schemas.target import (
    TargetCreate,
    TargetListResponse,
    TargetRead,
    TargetUpdate,
)
from app.services import target_service
from app.services.target_service import TargetNotFoundError

logger = get_logger(__name__)

router = APIRouter(prefix="/targets", tags=["Targets"])


@router.get(
    "",
    response_model=TargetListResponse,
    summary="List targets",
    description="Returns every registered target.",
)
def get_targets() -> TargetListResponse:
    items = target_service.list_targets()
    return TargetListResponse(items=items, count=len(items))


@router.post(
    "",
    response_model=TargetRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new target",
)
def create_target(payload: TargetCreate) -> TargetRead:
    target = target_service.create_target(payload)
    logger.info("Target created: %s (%s)", target.id, target.name)
    return target


@router.put(
    "/{target_id}",
    response_model=TargetRead,
    summary="Update an existing target",
)
def update_target(target_id: str, payload: TargetUpdate) -> TargetRead:
    try:
        target = target_service.update_target(target_id, payload)
    except TargetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Target updated: %s", target.id)
    return target


@router.delete(
    "/{target_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a target",
)
def delete_target(target_id: str) -> None:
    try:
        target_service.delete_target(target_id)
    except TargetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Target deleted: %s", target_id)
