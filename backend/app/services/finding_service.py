"""
Database-backed data access for Findings.

Follows the exact same pattern as `app/services/payload_service.py` /
`app/services/target_service.py`. Findings are only ever written by
`execution_service.py` (via `save_finding`), driven by the
FindingsEngine — there is no client-facing create endpoint.
"""

from __future__ import annotations

from typing import List

from app.db.base import get_session
from app.db.models import FindingORM
from app.models.finding import Finding


class FindingNotFoundError(Exception):
    """Raised when a finding id does not exist in the store."""

    def __init__(self, finding_id: str):
        self.finding_id = finding_id
        super().__init__(f"Finding '{finding_id}' was not found.")


def _to_domain(row: FindingORM) -> Finding:
    return Finding(
        id=row.id,
        execution_result_id=row.execution_result_id,
        title=row.title,
        description=row.description,
        owasp_category=row.owasp_category,
        severity=row.severity,
        confidence=row.confidence,
        evidence=row.evidence,
        recommendation=row.recommendation,
        status=row.status,
        created_at=row.created_at,
    )


def list_findings() -> List[Finding]:
    with get_session() as session:
        rows = session.query(FindingORM).order_by(FindingORM.created_at).all()
        return [_to_domain(row) for row in rows]


def get_finding(finding_id: str) -> Finding:
    with get_session() as session:
        row = session.get(FindingORM, finding_id)
        if row is None:
            raise FindingNotFoundError(finding_id)
        return _to_domain(row)


def save_finding(finding: Finding) -> Finding:
    with get_session() as session:
        row = FindingORM(**finding.model_dump())
        session.add(row)
        session.commit()
        session.refresh(row)
        return _to_domain(row)


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with get_session() as session:
        session.query(FindingORM).delete()
        session.commit()
