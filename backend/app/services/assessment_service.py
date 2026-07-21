"""
In-memory data access + business logic for Security Assessments.

Mirrors `app/services/target_service.py` and
`app/services/payload_service.py`: a process-local store behind a
small function-based API. An Assessment references a Target and a set
of Payloads by id — this layer validates those references exist (via
the target/payload services) and denormalizes `target_name` /
`payload_count` onto the stored record so the API doesn't need to do
joins on every read.

There is no execution engine yet — creating/updating an assessment
never actually runs anything against the target.
"""

from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock

from app.models.assessment import Assessment
from app.schemas.assessment import AssessmentCreate, AssessmentUpdate
from app.services import payload_service, target_service
from app.services.payload_service import PayloadNotFoundError
from app.services.target_service import TargetNotFoundError


class AssessmentNotFoundError(Exception):
    """Raised when an assessment id does not exist in the store."""

    def __init__(self, assessment_id: str):
        self.assessment_id = assessment_id
        super().__init__(f"Assessment '{assessment_id}' was not found.")


class InvalidReferenceError(Exception):
    """Raised when an assessment references a target/payload id that doesn't exist."""


# --- In-memory store ---
_store: dict[str, Assessment] = {}
_lock = Lock()


def _resolve_target_name(target_id: str) -> str:
    try:
        return target_service.get_target(target_id).name
    except TargetNotFoundError as exc:
        raise InvalidReferenceError(f"Target '{target_id}' was not found.") from exc


def _validate_payload_ids(payload_ids: list[str]) -> None:
    for payload_id in payload_ids:
        try:
            payload_service.get_payload(payload_id)
        except PayloadNotFoundError as exc:
            raise InvalidReferenceError(f"Payload '{payload_id}' was not found.") from exc


def list_assessments() -> list[Assessment]:
    with _lock:
        return list(_store.values())


def get_assessment(assessment_id: str) -> Assessment:
    with _lock:
        assessment = _store.get(assessment_id)
    if assessment is None:
        raise AssessmentNotFoundError(assessment_id)
    return assessment


def create_assessment(payload_in: AssessmentCreate) -> Assessment:
    target_name = _resolve_target_name(payload_in.target_id)
    _validate_payload_ids(payload_in.payload_ids)

    assessment = Assessment(
        name=payload_in.name,
        target_id=payload_in.target_id,
        target_name=target_name,
        payload_ids=payload_in.payload_ids,
        payload_count=len(payload_in.payload_ids),
        status=payload_in.status,
        risk_score=payload_in.risk_score,
        findings_count=payload_in.findings_count,
    )
    with _lock:
        _store[assessment.id] = assessment
    return assessment


def update_assessment(assessment_id: str, payload_in: AssessmentUpdate) -> Assessment:
    with _lock:
        existing = _store.get(assessment_id)
        if existing is None:
            raise AssessmentNotFoundError(assessment_id)

        updates = payload_in.model_dump(exclude_unset=True)

        if "target_id" in updates:
            updates["target_name"] = _resolve_target_name(updates["target_id"])

        if "payload_ids" in updates:
            _validate_payload_ids(updates["payload_ids"])
            updates["payload_count"] = len(updates["payload_ids"])

        updated = existing.model_copy(
            update={**updates, "updated_at": datetime.now(timezone.utc)}
        )
        _store[assessment_id] = updated
        return updated


def delete_assessment(assessment_id: str) -> None:
    with _lock:
        if assessment_id not in _store:
            raise AssessmentNotFoundError(assessment_id)
        del _store[assessment_id]


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with _lock:
        _store.clear()