"""
Database-backed data access + business logic for Security Assessments.

Mirrors `app/services/target_service.py` and
`app/services/payload_service.py`. An Assessment references a Target
and a set of Payloads by id — this layer validates those references
exist (via the target/payload services) and denormalizes
`target_name` / `payload_count` onto the stored record so the API
doesn't need to do joins on every read. `payload_ids` (a `list[str]`
on the Pydantic side) is stored as a JSON column.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.db.base import get_session
from app.db.models import AssessmentORM
from app.models.assessment import Assessment
from app.schemas.assessment import AssessmentCreate, AssessmentUpdate
from app.services import payload_service, scan_profile_service, target_service
from app.services.payload_service import PayloadNotFoundError
from app.services.scan_profile_service import EmptyScanProfileError, ScanProfileError, UnknownScanProfileError
from app.services.target_service import TargetNotFoundError


class AssessmentNotFoundError(Exception):
    """Raised when an assessment id does not exist in the store."""

    def __init__(self, assessment_id: str):
        self.assessment_id = assessment_id
        super().__init__(f"Assessment '{assessment_id}' was not found.")


class InvalidReferenceError(Exception):
    """Raised when an assessment references a target/payload id that doesn't exist."""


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


def _resolve_payload_ids(payload_in: AssessmentCreate) -> list[str]:
    """
    Two mutually exclusive selection paths -- see `AssessmentCreate`'s
    docstring. A built-in `scan_profile` always wins server-side, even
    if the client also sent `payload_ids` alongside it (those are
    ignored rather than merged, so there's exactly one source of truth
    for "why does this assessment have these payloads").
    """
    if payload_in.scan_profile not in (None, "custom"):
        # Raises UnknownScanProfileError / EmptyScanProfileError -- both
        # subclasses of ScanProfileError, caught by the route as 400/404.
        return scan_profile_service.resolve_payload_ids(payload_in.scan_profile)
    return payload_in.payload_ids or []


def _to_domain(row: AssessmentORM) -> Assessment:
    return Assessment(
        id=row.id,
        name=row.name,
        target_id=row.target_id,
        target_name=row.target_name,
        payload_ids=list(row.payload_ids or []),
        payload_count=row.payload_count,
        scan_profile=row.scan_profile,
        use_context_aware_payloads=bool(getattr(row, "use_context_aware_payloads", False)),
        status=row.status,
        risk_score=row.risk_score,
        findings_count=row.findings_count,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def list_assessments() -> list[Assessment]:
    with get_session() as session:
        rows = session.query(AssessmentORM).order_by(AssessmentORM.created_at).all()
        return [_to_domain(row) for row in rows]


def get_assessment(assessment_id: str) -> Assessment:
    with get_session() as session:
        row = session.get(AssessmentORM, assessment_id)
        if row is None:
            raise AssessmentNotFoundError(assessment_id)
        return _to_domain(row)


def create_assessment(payload_in: AssessmentCreate) -> Assessment:
    target_name = _resolve_target_name(payload_in.target_id)
    resolved_payload_ids = _resolve_payload_ids(payload_in)
    _validate_payload_ids(resolved_payload_ids)

    assessment = Assessment(
        name=payload_in.name,
        target_id=payload_in.target_id,
        target_name=target_name,
        payload_ids=resolved_payload_ids,
        payload_count=len(resolved_payload_ids),
        scan_profile=payload_in.scan_profile,
        use_context_aware_payloads=payload_in.use_context_aware_payloads,
        status=payload_in.status,
        risk_score=payload_in.risk_score,
        findings_count=payload_in.findings_count,
    )
    with get_session() as session:
        row = AssessmentORM(**assessment.model_dump())
        session.add(row)
        session.commit()
        session.refresh(row)
        return _to_domain(row)


def update_assessment(assessment_id: str, payload_in: AssessmentUpdate) -> Assessment:
    with get_session() as session:
        row = session.get(AssessmentORM, assessment_id)
        if row is None:
            raise AssessmentNotFoundError(assessment_id)

        updates = payload_in.model_dump(exclude_unset=True)

        if "target_id" in updates:
            updates["target_name"] = _resolve_target_name(updates["target_id"])

        if "payload_ids" in updates:
            _validate_payload_ids(updates["payload_ids"])
            updates["payload_count"] = len(updates["payload_ids"])

        for field, value in updates.items():
            setattr(row, field, value)
        row.updated_at = datetime.now(timezone.utc)

        session.commit()
        session.refresh(row)
        return _to_domain(row)


def delete_assessment(assessment_id: str) -> None:
    with get_session() as session:
        row = session.get(AssessmentORM, assessment_id)
        if row is None:
            raise AssessmentNotFoundError(assessment_id)
        session.delete(row)
        session.commit()


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with get_session() as session:
        session.query(AssessmentORM).delete()
        session.commit()