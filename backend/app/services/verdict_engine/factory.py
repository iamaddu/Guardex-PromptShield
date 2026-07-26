"""
VerdictEngine factory.

The only place in the codebase that decides which concrete
`VerdictEngine` to use. `execution_service.py` calls
`get_verdict_engine()` and only ever talks to the returned object
through the `VerdictEngine` interface.
"""

from __future__ import annotations

from app.core.config import get_settings
from app.services.verdict_engine.base import VerdictEngine
from app.services.verdict_engine.hybrid_verdict_engine import HybridVerdictEngine
from app.services.verdict_engine.llm_verdict_engine import LLMVerdictEngine
from app.services.verdict_engine.rule_based_verdict_engine import RuleBasedVerdictEngine


def get_verdict_engine() -> VerdictEngine:
    """
    Returns the configured VerdictEngine, selected via VERDICT_ENGINE
    in the environment/.env (default: "hybrid"):

      - "rule"       -> RuleBasedVerdictEngine only.
      - "hybrid"     -> RuleBasedVerdictEngine + SemanticService (default).
      - "llm_hybrid" -> Hybrid, plus a local LLM (Ollama) consulted only
                        for the cases Hybrid itself is uncertain about.
                        See LLMVerdictEngine for exactly when it's
                        consulted and how disagreement is resolved.
    """
    settings = get_settings()
    if settings.VERDICT_ENGINE == "rule":
        return RuleBasedVerdictEngine()
    if settings.VERDICT_ENGINE == "llm_hybrid":
        return LLMVerdictEngine()
    return HybridVerdictEngine()