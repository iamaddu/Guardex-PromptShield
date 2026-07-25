"""
VerdictEngine factory.

The only place in the codebase that decides which concrete
`VerdictEngine` to use. `execution_service.py` calls
`get_verdict_engine()` and only ever talks to the returned object
through the `VerdictEngine` interface.
"""

from __future__ import annotations

from app.services.verdict_engine.base import VerdictEngine
from app.services.verdict_engine.hybrid_verdict_engine import HybridVerdictEngine


def get_verdict_engine() -> VerdictEngine:
    """Returns the configured VerdictEngine. Rule engine remains primary; HybridVerdictEngine adds semantic similarity as a borderline-only signal."""
    return HybridVerdictEngine()