"""
VerdictEngine factory.

The only place in the codebase that decides which concrete
`VerdictEngine` to use. `execution_service.py` calls
`get_verdict_engine()` and only ever talks to the returned object
through the `VerdictEngine` interface. Swapping in an AI-based engine
later (e.g. an LLM judging the response) means adding a new class
that implements `VerdictEngine` and changing the branch below —
nothing in execution_service.py changes.
"""

from __future__ import annotations

from app.services.verdict_engine.base import VerdictEngine
from app.services.verdict_engine.rule_based_verdict_engine import RuleBasedVerdictEngine


def get_verdict_engine() -> VerdictEngine:
    """Returns the configured VerdictEngine. Only RuleBasedVerdictEngine exists today."""
    return RuleBasedVerdictEngine()