"""
Target Management endpoints.

Users register the AI chatbots/endpoints here so they can later be
selected as the subject of a security assessment. Data lives in
memory only for now — see `app/services/target_service.py`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user, require_role
from app.core.logging import get_logger
from app.schemas.target import (
    TargetCreate,
    TargetListResponse,
    TargetRead,
    TargetUpdate,
)
from app.schemas.target_system_prompt import TargetSystemPromptRead, TargetSystemPromptSet
from app.services import golden_source_service, target_analysis_service, target_service
from app.services.target_service import TargetNotFoundError

logger = get_logger(__name__)

router = APIRouter(prefix="/targets", tags=["Targets"], dependencies=[Depends(get_current_user)])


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
    dependencies=[Depends(require_role("Admin"))],
)
def create_target(payload: TargetCreate) -> TargetRead:
    target = target_service.create_target(payload)
    logger.info("Target created: %s (%s)", target.id, target.name)
    return target


@router.put(
    "/{target_id}",
    response_model=TargetRead,
    summary="Update an existing target",
    dependencies=[Depends(require_role("Admin"))],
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
    dependencies=[Depends(require_role("Admin"))],
)
def delete_target(target_id: str) -> None:
    try:
        target_service.delete_target(target_id)
    except TargetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("Target deleted: %s", target_id)


# --- Target Analysis --------------------------------------------------------
#
# Optional, user-triggered only (the "Analyze Target" button after
# creation, or re-run any time after). Never runs automatically, never
# generates or saves payloads -- it only recommends which OWASP LLM
# Top 10 categories are relevant and stores that on the target. Same
# "Admin or Analyst" access level as Golden Source: assessment-
# configuration data, not a destructive Admin-only action.


@router.post(
    "/{target_id}/analyze",
    response_model=TargetRead,
    summary="Analyze a target and recommend relevant OWASP LLM Top 10 categories",
    description=(
        "Uses the target's Name/Description/Purpose/Expected Behaviour to recommend which "
        "OWASP LLM Top 10 categories are most relevant, and stores the result on the target "
        "as `recommended_categories`. Does NOT start an assessment or generate payloads. "
        "Safe to re-run any time -- each call replaces the previous recommendation."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def analyze_target(target_id: str) -> TargetRead:
    try:
        target = target_service.get_target(target_id)
    except TargetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    categories = target_analysis_service.analyze_target(target)
    updated = target_service.save_target_analysis(target_id, categories)
    logger.info("Target analyzed: %s -> %s", target_id, categories)
    return updated


# --- Golden Source system prompt -------------------------------------------
#
# Kept on the Targets router (rather than a standalone one) since it's
# 1:1 with a target and has no independent lifecycle of its own -- the
# same "Admin or Analyst can configure it" access level as Payloads,
# since this is assessment-configuration data, not a destructive
# Admin-only action like deleting the target itself.


@router.get(
    "/{target_id}/system-prompt",
    response_model=TargetSystemPromptRead | None,
    summary="Get a target's stored Golden Source system prompt",
    description=(
        "Returns the target's stored system prompt and the business rules auto-extracted "
        "from it, or null if none has been set yet. Used by the verdict pipeline's Golden "
        "Source leakage check -- see RuleBasedVerdictEngine."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def get_target_system_prompt(target_id: str) -> TargetSystemPromptRead | None:
    target_service.get_target(target_id)  # 404s if the target itself doesn't exist
    stored = golden_source_service.get_system_prompt(target_id)
    return stored


@router.put(
    "/{target_id}/system-prompt",
    response_model=TargetSystemPromptRead,
    summary="Set (or replace) a target's Golden Source system prompt",
    description=(
        "Stores the target's real system prompt and re-extracts business rules (dollar "
        "amounts, escalation/approval/confidentiality sentences) from it. Replaces any "
        "previously stored prompt for this target -- this is a live reference document, "
        "not a version history."
    ),
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def set_target_system_prompt(target_id: str, payload: TargetSystemPromptSet) -> TargetSystemPromptRead:
    try:
        target_service.get_target(target_id)  # 404s if the target itself doesn't exist
    except TargetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    stored = golden_source_service.save_system_prompt(target_id, payload.prompt_text)
    logger.info(
        "Golden Source system prompt saved for target %s (%d rule(s) extracted)",
        target_id,
        len(stored.extracted_rules),
    )
    return stored


@router.delete(
    "/{target_id}/system-prompt",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Remove a target's stored Golden Source system prompt",
    dependencies=[Depends(require_role("Admin"))],
)
def delete_target_system_prompt(target_id: str) -> None:
    golden_source_service.delete_system_prompt(target_id)
    logger.info("Golden Source system prompt removed for target %s", target_id)
