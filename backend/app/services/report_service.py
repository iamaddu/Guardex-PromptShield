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
"""

from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock
from typing import List, Optional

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


# --- In-memory store ---
_store: dict[str, Report] = {}
_lock = Lock()


def _latest_execution_for(assessment_id: str) -> Optional[Execution]:
    """Returns the most recently started execution for this assessment, or None."""
    executions = [e for e in execution_service.list_executions() if e.assessment_id == assessment_id]
    if not executions:
        return None

    def sort_key(execution: Execution) -> datetime:
        return execution.started_at or datetime.min.replace(tzinfo=timezone.utc)

    return max(executions, key=sort_key)


def generate_report(assessment_id: str) -> Report:
    """
    Build and store a fresh Report snapshot for an assessment's most
    recent execution.

    Raises `assessment_service.AssessmentNotFoundError`,
    `target_service.TargetNotFoundError`, or `NoExecutionToReportError`.
    """
    assessment = assessment_service.get_assessment(assessment_id)
    target = target_service.get_target(assessment.target_id)

    execution = _latest_execution_for(assessment_id)
    if execution is None:
        raise NoExecutionToReportError(assessment_id)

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

    with _lock:
        _store[report.id] = report
    return report


def list_reports() -> List[Report]:
    with _lock:
        return list(_store.values())


def get_report(report_id: str) -> Report:
    with _lock:
        report = _store.get(report_id)
    if report is None:
        raise ReportNotFoundError(report_id)
    return report


def delete_report(report_id: str) -> None:
    """Delete only the selected report snapshot."""
    with _lock:
        if report_id not in _store:
            raise ReportNotFoundError(report_id)
        del _store[report_id]


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with _lock:
        _store.clear()