"""
Report Generation endpoints.

Reports are generated on demand from an Assessment's most recent
execution (see `app/services/report_service.py`) -- there is no
free-form create body, only a generate action plus read/download
access. Data lives in memory only for now.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response

from app.api.deps import get_current_user, require_role
from app.core.logging import get_logger
from app.models.report import Report
from app.schemas.report import ReportDetailRead, ReportListItemRead, ReportListResponse
from app.services import report_service
from app.services.assessment_service import AssessmentNotFoundError
from app.services.report_pdf_builder import build_report_pdf
from app.services.report_service import NoExecutionToReportError, ReportNotFoundError
from app.services.target_service import TargetNotFoundError

logger = get_logger(__name__)

router = APIRouter(prefix="/reports", tags=["Reports"], dependencies=[Depends(get_current_user)])


def _to_list_item(report: Report) -> ReportListItemRead:
    return ReportListItemRead(
        id=report.id,
        assessment_id=report.assessment_id,
        assessment_name=report.assessment_name,
        target_name=report.target_name,
        execution_id=report.execution_id,
        total_payloads=report.total_payloads,
        completed_payloads=report.completed_payloads,
        risk_score=report.risk_score,
        risk_level=report.risk_level,
        finding_count=len(report.findings),
        generated_at=report.generated_at,
    )


@router.get(
    "",
    response_model=ReportListResponse,
    summary="List generated reports",
)
def get_reports() -> ReportListResponse:
    items = [_to_list_item(r) for r in report_service.list_reports()]
    return ReportListResponse(items=items, count=len(items))


@router.get(
    "/{report_id}",
    response_model=ReportDetailRead,
    summary="Get a report, including its findings and payload results",
)
def get_report(report_id: str) -> ReportDetailRead:
    try:
        report = report_service.get_report(report_id)
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ReportDetailRead(**report.model_dump())


@router.delete(
    "/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a generated report",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def delete_report(report_id: str) -> None:
    try:
        report_service.delete_report(report_id)
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/generate/{assessment_id}",
    response_model=ReportDetailRead,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a report for an assessment's most recent execution",
    dependencies=[Depends(require_role("Admin", "Analyst"))],
)
def generate_report(assessment_id: str) -> ReportDetailRead:
    try:
        report = report_service.generate_report(assessment_id)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TargetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except NoExecutionToReportError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    logger.info("Report generated: %s (assessment %s)", report.id, assessment_id)
    return ReportDetailRead(**report.model_dump())


@router.get(
    "/{report_id}/pdf",
    summary="Download a report as a PDF file",
)
def download_report_pdf(report_id: str) -> Response:
    try:
        report = report_service.get_report(report_id)
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    pdf_bytes = build_report_pdf(report)
    filename = f"promptshield-report-{report.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )