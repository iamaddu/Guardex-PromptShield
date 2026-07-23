"""
RiskEngine factory.

The only place in the codebase that decides which concrete
`RiskEngine` to use. `execution_service.py` calls `get_risk_engine()`
and only ever talks to the returned object through the `RiskEngine`
interface. Swapping in an AI-based engine later means adding a new
class that implements `RiskEngine` and changing the branch below —
nothing in execution_service.py changes.
"""

from __future__ import annotations

from app.services.risk_engine.base import RiskEngine
from app.services.risk_engine.rule_based_risk_engine import RuleBasedRiskEngine


def get_risk_engine() -> RiskEngine:
    """Returns the configured RiskEngine. Only RuleBasedRiskEngine exists today."""
    return RuleBasedRiskEngine()