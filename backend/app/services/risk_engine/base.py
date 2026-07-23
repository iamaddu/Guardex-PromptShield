"""
RiskEngine abstraction.

Mirrors the same factory pattern as `app/services/verdict_engine/` and
`app/services/findings/`. Unlike those two (which operate on a single
payload/response and a single ExecutionResult, respectively), a
RiskEngine operates on the FULL list of `Finding`s an assessment
produced — it is an aggregate, computed once an execution finishes,
not a per-payload step in the loop.

`execution_service.py` never computes a risk score itself — it only
calls `get_risk_engine().calculate(findings)`. Today the only
implementation is `RuleBasedRiskEngine` (fixed severity weights x
confidence, no AI). A future AI-based engine plugs in via the same
interface, with one line changed in `factory.py`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Literal

from pydantic import BaseModel, Field

from app.models.finding import Finding

RiskLevel = Literal["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]


class FindingContribution(BaseModel):
    """How much a single finding contributed to the overall risk score."""

    finding: str
    score: float


class ScoreBreakdown(BaseModel):
    """Count of findings at each severity level that fed into the score."""

    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    informational: int = 0


class RiskEngineResult(BaseModel):
    """What a RiskEngine returns for a full set of findings."""

    risk_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    finding_count: int
    score_breakdown: ScoreBreakdown
    finding_contributions: List[FindingContribution]


class RiskEngine(ABC):
    """Interface every risk scoring engine implementation must follow."""

    @abstractmethod
    def calculate(self, findings: List[Finding]) -> RiskEngineResult:
        """Convert a list of Findings into a normalized 0-100 risk score, level, breakdown, and per-finding contributions."""