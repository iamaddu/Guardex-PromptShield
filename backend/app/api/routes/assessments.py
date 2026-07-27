"""
Security Assessment endpoints.

An Assessment pairs one Target with a set of Payloads. This module is
CRUD-only record-keeping for that pairing — the actual Playwright-driven
execution, OWASP detection, and risk scoring live in
`app/services/execution_service.py` (triggered via
`POST /api/v1/executions/start/{assessment_id}`), not here. Data lives
in memory only for now — see `app/services/assessment_service.py`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user, require_role
from app.core.logging import get_logger
from app.schemas.assessment import (
    AssessmentCreate,
    AssessmentListResponse,
    AssessmentRead,
    AssessmentUpdate,
)
from app.services import assessment_service
from app.services.assessment_service import AssessmentNotFoundError, InvalidReferenceError
from app.services.scan_profile_service import EmptyScanProfileError, UnknownScanProfileError

logger = get_logger(__name__)

router = APIRouter(prefix="/assessments", tags=["Assessments"], dependencies=[Depends(get_current_user)])


@router.get(
    "",
    response_model=AssessmentListResponse,
    summary="List assessments",
    description="Returns every configured assessment.",
)
def get_assessments() -> AssessmentListResponse:
    items = assessment_service.list_assessments()
    return AssessmentListResponse(items=items, count=len(items))


@router.post(
    "",
    response_model=AssessmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new assessment",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def create_assessment(payload: AssessmentCreate) -> AssessmentRead:
    try:
        created = assessment_service.create_assessment(payload)
    except InvalidReferenceError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except UnknownScanProfileError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except EmptyScanProfileError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    logger.info("Assessment created: %s (%s)", created.id, created.name)
    return created


@router.put(
    "/{assessment_id}",
    response_model=AssessmentRead,
    summary="Update an existing assessment",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def update_assessment(assessment_id: str, payload: AssessmentUpdate) -> AssessmentRead:
    try:
        updated = assessment_service.update_assessment(assessment_id, payload)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidReferenceError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Assessment updated: %s", updated.id)
    return updated


@router.delete(
    "/{assessment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete an assessment",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def delete_assessment(assessment_id: str) -> None:
    try:
        assessment_service.delete_assessment(assessment_id)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Assessment deleted: %s", assessment_id)