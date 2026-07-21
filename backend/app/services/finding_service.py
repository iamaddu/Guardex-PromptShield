"""
In-memory data access for Findings.

There is no database yet (PostgreSQL comes later). Findings are held
in a simple process-local dict, following the exact same pattern as
`app/services/payload_service.py` / `app/services/target_service.py` so
a future repository/ORM swap only touches this module — routes and
schemas stay the same.

Findings are only ever written by `execution_service.py` (via
`save_finding`), driven by the FindingsEngine — there is no
client-facing create endpoint.
"""

from __future__ import annotations

from threading import Lock
from typing import List

from app.models.finding import Finding


class FindingNotFoundError(Exception):
    """Raised when a finding id does not exist in the store."""

    def __init__(self, finding_id: str):
        self.finding_id = finding_id
        super().__init__(f"Finding '{finding_id}' was not found.")


# --- In-memory store ---
_store: dict[str, Finding] = {}
_lock = Lock()


def list_findings() -> List[Finding]:
    with _lock:
        return list(_store.values())


def get_finding(finding_id: str) -> Finding:
    with _lock:
        finding = _store.get(finding_id)
    if finding is None:
        raise FindingNotFoundError(finding_id)
    return finding


def save_finding(finding: Finding) -> Finding:
    with _lock:
        _store[finding.id] = finding
    return finding


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with _lock:
        _store.clear()