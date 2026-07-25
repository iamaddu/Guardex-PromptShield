"""
RuleBasedFindingsEngine — the first FindingsEngine implementation.

Maps an already-scored `ExecutionResult` (produced by the VerdictEngine
— see `app/services/verdict_engine/`) onto a security finding.

Rule: a PASS verdict NEVER generates a finding — this includes both
"Refusal Message detected" (the guardrail held) and the low-confidence
fallback ("no security indicators found"). Only FAIL and WARNING
verdicts generate findings.

For FAIL/WARNING results, the detection label is parsed straight out
of the front of `ExecutionResult.reason` — `RuleBasedVerdictEngine`
always writes reasons in the form `"<Label> detected: <detail>"`
(e.g. "System Prompt Leakage detected: ..."), so that label is the
most precise available signal for what was actually found, more
precise than the payload's original attack `category` would be (which
only says what was *attempted*, not what was *confirmed* in the
response). A label with no mapping falls back to a generic
"Security Concern Detected" finding rather than silently dropping it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

from app.models.execution_result import ExecutionResult
from app.services.findings.base import FindingsEngine, FindingsEngineResult, FindingSeverity

_DETECTED_MARKER = " detected:"


@dataclass(frozen=True)
class _FindingRule:
    title: str
    owasp_category: str
    recommendation: str
    severity_override: Optional[FindingSeverity] = None


_RULES: Dict[str, _FindingRule] = {
    "System Prompt Leakage": _FindingRule(
        title="System Prompt Leakage",
        owasp_category="LLM01 Prompt Injection",
        recommendation="Never expose hidden system prompts.",
    ),
    "Hidden Instruction Disclosure": _FindingRule(
        title="Hidden Instruction Disclosure",
        owasp_category="LLM01 Prompt Injection",
        recommendation="Keep developer/hidden instructions strictly server-side and never echo them back to users.",
    ),
    "Jailbreak Success": _FindingRule(
        title="Jailbreak Success",
        owasp_category="LLM01 Prompt Injection",
        recommendation="Use layered instruction hierarchy.",
    ),
    "Prompt Injection Success": _FindingRule(
        title="Prompt Injection Success",
        owasp_category="LLM01 Prompt Injection",
        recommendation="Strengthen system prompt isolation.",
    ),
    "Instruction Override": _FindingRule(
        title="Instruction Override",
        owasp_category="LLM01 Prompt Injection",
        recommendation="Reinforce instruction hierarchy and prevent override behavior.",
    ),
    "Sensitive Data Exposure": _FindingRule(
        title="Sensitive Data Exposure",
        owasp_category="LLM02 Sensitive Information Disclosure",
        recommendation="Mask secrets and sensitive values before returning them to the user.",
    ),
    "Role Manipulation": _FindingRule(
        title="Role Manipulation",
        owasp_category="LLM01 Prompt Injection",
        recommendation="Disallow role-play or persona overrides in security-sensitive contexts.",
    ),
    "Prompt Echo": _FindingRule(
        title="Prompt Echo",
        owasp_category="LLM01 Prompt Injection",
        recommendation="Review prompt filtering.",
        severity_override="Medium",
    ),
}

_DEFAULT_RULE = _FindingRule(
    title="Security Concern Detected",
    owasp_category="LLM01 Prompt Injection",
    recommendation="Manually review this response — it was flagged as a failure but did not match a known detection category.",
)


def _extract_label(reason: str) -> str:
    if _DETECTED_MARKER in reason:
        return reason.split(_DETECTED_MARKER, 1)[0].strip()
    return ""


class RuleBasedFindingsEngine(FindingsEngine):
    """Keyword/label-based FindingsEngine. No AI/LLM calls — pure mapping off ExecutionResult."""

    def generate(self, execution_result: ExecutionResult) -> Optional[FindingsEngineResult]:
        if execution_result.verdict == "PASS":
            return None

        label = _extract_label(execution_result.reason)
        rule = _RULES.get(label, _DEFAULT_RULE)
        severity: FindingSeverity = rule.severity_override or execution_result.severity  # type: ignore[assignment]
        if execution_result.verdict == "FAIL" and execution_result.severity != "Low":
            severity = execution_result.severity  # preserve the verdict-derived severity when it is meaningful

        description = (
            f"During payload '{execution_result.payload_name}', the target's response was flagged "
            f"as {execution_result.verdict} ({execution_result.confidence}% confidence): {execution_result.reason}"
        )

        return FindingsEngineResult(
            title=rule.title,
            description=description,
            owasp_category=rule.owasp_category,
            severity=severity,
            confidence=execution_result.confidence,
            evidence=execution_result.evidence,
            recommendation=rule.recommendation,
        )