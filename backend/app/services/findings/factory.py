"""
FindingsEngine factory.

The only place in the codebase that decides which concrete
`FindingsEngine` to use. `execution_service.py` calls
`get_findings_engine()` and only ever talks to the returned object
through the `FindingsEngine` interface. Swapping in an AI-based engine
later means adding a new class that implements `FindingsEngine` and
changing the branch below — nothing in execution_service.py changes.
"""

from __future__ import annotations

from app.services.findings.base import FindingsEngine
from app.services.findings.rule_based_findings_engine import RuleBasedFindingsEngine


def get_findings_engine() -> FindingsEngine:
    """Returns the configured FindingsEngine. Only RuleBasedFindingsEngine exists today."""
    return RuleBasedFindingsEngine()