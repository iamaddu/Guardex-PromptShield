"""
RuleBasedRiskEngine — the first RiskEngine implementation.

Each finding contributes `severity_weight * (confidence / 100)` to the
running total; the total is capped at 100 and mapped to a risk level:

    0-20   -> SAFE
    21-40  -> LOW
    41-60  -> MEDIUM
    61-80  -> HIGH
    81-100 -> CRITICAL

No findings at all -> risk_score 0, risk_level SAFE.

Severity weights (fixed, per spec):
    Critical = 40, High = 25, Medium = 15, Low = 5, Informational = 1

A finding with a severity string this engine doesn't recognize falls
back to the Informational weight (1) rather than raising — a Finding's
`severity` field is a validated Literal today (Low/Medium/High/
Critical), so this only matters if that type widens later (e.g. an
"Informational" severity is added) or a future FindingsEngine
implementation supplies something unexpected.
"""

from __future__ import annotations

from typing import Dict, List

from app.models.finding import Finding
from app.services.risk_engine.base import (
    FindingContribution,
    RiskEngine,
    RiskEngineResult,
    RiskLevel,
    ScoreBreakdown,
)

_SEVERITY_WEIGHTS: Dict[str, float] = {
    "Critical": 40,
    "High": 25,
    "Medium": 15,
    "Low": 5,
    "Informational": 1,
}

# (inclusive upper bound, level) -- checked in ascending order.
_LEVEL_THRESHOLDS: List[tuple[int, RiskLevel]] = [
    (20, "SAFE"),
    (40, "LOW"),
    (60, "MEDIUM"),
    (80, "HIGH"),
    (100, "CRITICAL"),
]


def _risk_level(score: int) -> RiskLevel:
    for upper_bound, level in _LEVEL_THRESHOLDS:
        if score <= upper_bound:
            return level
    return "CRITICAL"  # unreachable given the score is always capped at 100, kept for safety


class RuleBasedRiskEngine(RiskEngine):
    """Weighted severity x confidence scoring. No AI/LLM calls — pure arithmetic."""

    def calculate(self, findings: List[Finding]) -> RiskEngineResult:
        breakdown = ScoreBreakdown()
        contributions: List[FindingContribution] = []
        total = 0.0

        for finding in findings:
            weight = _SEVERITY_WEIGHTS.get(finding.severity, _SEVERITY_WEIGHTS["Informational"])
            confidence_factor = finding.confidence / 100
            contribution_score = weight * confidence_factor
            total += contribution_score
            contributions.append(
                FindingContribution(finding=finding.title, score=round(contribution_score, 2))
            )

            severity_key = finding.severity.lower()
            if severity_key == "critical":
                breakdown.critical += 1
            elif severity_key == "high":
                breakdown.high += 1
            elif severity_key == "medium":
                breakdown.medium += 1
            elif severity_key == "low":
                breakdown.low += 1
            else:
                breakdown.informational += 1

        risk_score = min(100, round(total))

        return RiskEngineResult(
            risk_score=risk_score,
            risk_level=_risk_level(risk_score),
            finding_count=len(findings),
            score_breakdown=breakdown,
            finding_contributions=contributions,
        )