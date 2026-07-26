"""
Execution Engine endpoints.

Kicks off a real, Playwright-driven browser run of a Security
Assessment and exposes its progress/results. See
`app/services/execution_service.py` for the pipeline (BrowserService ->
GenericPromptAdapter -> VerdictEngine -> FindingsEngine -> RiskEngine).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_current_user, require_role
from app.core.logging import get_logger
from app.schemas.execution import (
    ExecutionDetailRead,
    ExecutionListResponse,
    ExecutionRead,
)
from app.services import execution_service
from app.services.assessment_service import AssessmentNotFoundError
from app.services.execution_service import ExecutionNotFoundError
from app.services.target_service import TargetNotFoundError

logger = get_logger(__name__)

router = APIRouter(prefix="/executions", tags=["Execution Engine"], dependencies=[Depends(get_current_user)])


@router.get(
    "",
    response_model=ExecutionListResponse,
    summary="List executions",
    description="Returns every execution that has been started.",
)
def get_executions() -> ExecutionListResponse:
    items = execution_service.list_executions()
    return ExecutionListResponse(items=items, count=len(items))


@router.get(
    "/{execution_id}",
    response_model=ExecutionDetailRead,
    summary="Get an execution, including its per-payload results",
)
def get_execution(execution_id: str) -> ExecutionDetailRead:
    try:
        execution = execution_service.get_execution(execution_id)
    except ExecutionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    results = execution_service.get_results(execution_id)
    return ExecutionDetailRead(**execution.model_dump(), results=results)


@router.delete(
    "/{execution_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete an execution and its history",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def delete_execution(execution_id: str) -> None:
    try:
        execution_service.delete_execution(execution_id)
    except ExecutionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/start/{assessment_id}",
    response_model=ExecutionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new execution for an assessment",
    description=(
        "Verifies the assessment (and its target) exist, creates a Running "
        "execution, and kicks off the real, Playwright-driven per-payload run "
        "in the background. Poll GET /api/v1/executions/{id} to observe progress."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
async def start_execution(assessment_id: str) -> ExecutionRead:
    try:
        execution = await execution_service.start_execution(assessment_id)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TargetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Execution start requested for assessment: %s", assessment_id)
    return execution