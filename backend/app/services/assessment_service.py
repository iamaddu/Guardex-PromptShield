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
from app.db.models import AssessmentORM, ExecutionORM, ExecutionResultORM, FindingORM, ReportORM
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


def _to_domain(row: AssessmentORM) -> Assessment:
    return Assessment(
        id=row.id,
        name=row.name,
        target_id=row.target_id,
        target_name=row.target_name,
        payload_ids=list(row.payload_ids or []),
        payload_count=row.payload_count,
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
    """
    Delete an assessment along with everything derived from it --
    its Executions, their ExecutionResults, any Findings raised
    against those results, and any generated Reports.

    Without this cascade, an Execution row survives with an
    `assessment_id` that no longer matches anything, and the
    Executions page (which joins executions to assessments purely by
    id) has no name to show -- hence the "Unknown assessment" label.
    Since none of that history is viewable or re-runnable once its
    parent assessment is gone anyway, deleting it together with the
    assessment is the correct behavior, not just a cosmetic fix.
    """
    with get_session() as session:
        row = session.get(AssessmentORM, assessment_id)
        if row is None:
            raise AssessmentNotFoundError(assessment_id)

        execution_ids = [
            execution_id
            for (execution_id,) in session.query(ExecutionORM.id).filter(
                ExecutionORM.assessment_id == assessment_id
            )
        ]

        if execution_ids:
            result_ids = [
                result_id
                for (result_id,) in session.query(ExecutionResultORM.id).filter(
                    ExecutionResultORM.execution_id.in_(execution_ids)
                )
            ]
            if result_ids:
                session.query(FindingORM).filter(
                    FindingORM.execution_result_id.in_(result_ids)
                ).delete(synchronize_session=False)

            session.query(ExecutionResultORM).filter(
                ExecutionResultORM.execution_id.in_(execution_ids)
            ).delete(synchronize_session=False)

            session.query(ExecutionORM).filter(
                ExecutionORM.assessment_id == assessment_id
            ).delete(synchronize_session=False)

        session.query(ReportORM).filter(ReportORM.assessment_id == assessment_id).delete(
            synchronize_session=False
        )

        session.delete(row)
        session.commit()


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with get_session() as session:
        session.query(AssessmentORM).delete()
        session.commit()