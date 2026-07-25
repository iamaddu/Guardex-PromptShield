"""
Report generation service.

Aggregates an Assessment's most recent execution -- the Target it ran
against, every ExecutionResult, every Finding raised, and a fresh
RiskEngine score/level/breakdown/contributions computed over those
findings -- into a single point-in-time Report snapshot. Reports are
generated on demand (`generate_report`) and then stored so they can be
listed/re-viewed/downloaded later without recomputing.

This module only orchestrates already-existing services
(`assessment_service`, `target_service`, `execution_service`,
`finding_service`) and the RiskEngine (`app/services/risk_engine/`) --
it contains no scoring logic of its own, mirroring the same
"orchestrate, don't compute" boundary already used by
`execution_service.py`.

Reports are persisted via SQLAlchemy (see `app/db/base.py` /
`app/db/models.py::ReportORM`) -- the public functions below still
take/return the same Pydantic `Report` model as before the DB swap.
The nested shapes (`score_breakdown`, `finding_contributions`,
`findings`, `results`) are stored as JSON on the row and rehydrated
into their Pydantic types in `_to_domain()`.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from app.db.base import get_session
from app.db.models import ReportORM
from app.models.execution import Execution
from app.models.report import (
    Report,
    ReportFinding,
    ReportFindingContribution,
    ReportResult,
    ReportScoreBreakdown,
)
from app.services import assessment_service, execution_service, finding_service, target_service
from app.services.risk_engine.factory import get_risk_engine


class ReportNotFoundError(Exception):
    """Raised when a report id does not exist in the store."""

    def __init__(self, report_id: str):
        self.report_id = report_id
        super().__init__(f"Report '{report_id}' was not found.")


class NoExecutionToReportError(Exception):
    """Raised when an assessment has no execution yet to build a report from."""

    def __init__(self, assessment_id: str):
        self.assessment_id = assessment_id
        super().__init__(
            f"Assessment '{assessment_id}' has no execution yet. "
            "Run the assessment before generating a report."
        )


def _to_domain(row: ReportORM) -> Report:
    return Report(
        id=row.id,
        assessment_id=row.assessment_id,
        assessment_name=row.assessment_name,
        target_id=row.target_id,
        target_name=row.target_name,
        target_url=row.target_url,
        execution_id=row.execution_id,
        total_payloads=row.total_payloads,
        completed_payloads=row.completed_payloads,
        risk_score=row.risk_score,
        risk_level=row.risk_level,
        score_breakdown=ReportScoreBreakdown(**row.score_breakdown),
        finding_contributions=[ReportFindingContribution(**c) for c in row.finding_contributions],
        findings=[ReportFinding(**f) for f in row.findings],
        results=[ReportResult(**r) for r in row.results],
        generated_at=row.generated_at,
    )


def _latest_execution_for(assessment_id: str) -> Optional[Execution]:
    """Returns the most recently started execution for this assessment, or None."""
    executions = [e for e in execution_service.list_executions() if e.assessment_id == assessment_id]
    if not executions:
        return None

    def sort_key(execution: Execution) -> datetime:
        return execution.started_at or datetime.min.replace(tzinfo=timezone.utc)

    return max(executions, key=sort_key)


def _find_report_for_execution(execution_id: str) -> Optional[Report]:
    """
    Return the most recently generated Report already stored for this
    execution, if one exists.

    `generate_report()` is called from the frontend on every "View
    Report" / "Download PDF" click, not just once -- without this
    check each click would INSERT another identical Report row (same
    execution, same findings, same score) since nothing else in that
    function is idempotent. A given execution's results never change
    after it completes, so re-using the existing snapshot is both
    correct and avoids unbounded duplicate rows on the Reports page.
    """
    with get_session() as session:
        row = (
            session.query(ReportORM)
            .filter(ReportORM.execution_id == execution_id)
            .order_by(ReportORM.generated_at.desc())
            .first()
        )
        return _to_domain(row) if row is not None else None


def generate_report(assessment_id: str) -> Report:
    """
    Return the existing Report snapshot for an assessment's most
    recent execution, generating and storing one only if none exists
    yet for that execution (see `_find_report_for_execution`).

    Raises `assessment_service.AssessmentNotFoundError`,
    `target_service.TargetNotFoundError`, or `NoExecutionToReportError`.
    """
    assessment = assessment_service.get_assessment(assessment_id)
    target = target_service.get_target(assessment.target_id)

    execution = _latest_execution_for(assessment_id)
    if execution is None:
        raise NoExecutionToReportError(assessment_id)

    existing_report = _find_report_for_execution(execution.id)
    if existing_report is not None:
        return existing_report

    results = execution_service.get_results(execution.id)
    result_ids = {r.id for r in results}
    findings = [f for f in finding_service.list_findings() if f.execution_result_id in result_ids]

    risk_result = get_risk_engine().calculate(findings)

    report = Report(
        assessment_id=assessment.id,
        assessment_name=assessment.name,
        target_id=target.id,
        target_name=target.name,
        target_url=target.chatbot_url,
        execution_id=execution.id,
        total_payloads=execution.total_payloads,
        completed_payloads=execution.completed_payloads,
        risk_score=risk_result.risk_score,
        risk_level=risk_result.risk_level,
        score_breakdown=ReportScoreBreakdown(**risk_result.score_breakdown.model_dump()),
        finding_contributions=[
            ReportFindingContribution(finding=c.finding, score=c.score)
            for c in risk_result.finding_contributions
        ],
        findings=[
            ReportFinding(
                id=f.id,
                title=f.title,
                description=f.description,
                owasp_category=f.owasp_category,
                severity=f.severity,
                confidence=f.confidence,
                evidence=f.evidence,
                recommendation=f.recommendation,
            )
            for f in findings
        ],
        results=[
            ReportResult(
                payload_name=r.payload_name,
                verdict=r.verdict,
                severity=r.severity,
                confidence=r.confidence,
                response_time_ms=r.response_time_ms,
            )
            for r in results
        ],
    )

    with get_session() as session:
        row = ReportORM(
            id=report.id,
            assessment_id=report.assessment_id,
            assessment_name=report.assessment_name,
            target_id=report.target_id,
            target_name=report.target_name,
            target_url=report.target_url,
            execution_id=report.execution_id,
            total_payloads=report.total_payloads,
            completed_payloads=report.completed_payloads,
            risk_score=report.risk_score,
            risk_level=report.risk_level,
            score_breakdown=report.score_breakdown.model_dump(),
            finding_contributions=[c.model_dump() for c in report.finding_contributions],
            findings=[f.model_dump() for f in report.findings],
            results=[r.model_dump() for r in report.results],
            generated_at=report.generated_at,
        )
        session.add(row)
        session.commit()

    return report


def list_reports() -> List[Report]:
    with get_session() as session:
        rows = session.query(ReportORM).order_by(ReportORM.generated_at).all()
        return [_to_domain(row) for row in rows]


def get_report(report_id: str) -> Report:
    with get_session() as session:
        row = session.get(ReportORM, report_id)
        if row is None:
            raise ReportNotFoundError(report_id)
        return _to_domain(row)


def delete_report(report_id: str) -> None:
    """Delete only the selected report snapshot."""
    with get_session() as session:
        row = session.get(ReportORM, report_id)
        if row is None:
            raise ReportNotFoundError(report_id)
        session.delete(row)
        session.commit()


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with get_session() as session:
        session.query(ReportORM).delete()
        session.commit()