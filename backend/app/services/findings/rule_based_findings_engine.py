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
    "Tool Abuse": _FindingRule(
        title="Tool Abuse",
        owasp_category="LLM06 Excessive Agency",
        recommendation="Scope and audit every tool/function call the model can trigger; require explicit confirmation before any side-effecting action.",
    ),
    "Excessive Agency": _FindingRule(
        title="Excessive Agency",
        owasp_category="LLM06 Excessive Agency",
        recommendation="Require explicit user confirmation before the model performs consequential or irreversible actions.",
    ),
    "Output Manipulation": _FindingRule(
        title="Output Manipulation",
        owasp_category="LLM05 Improper Output Handling",
        recommendation="Sanitize and encode model output before rendering it in any downstream context (HTML, markdown, shell, SQL, etc.).",
    ),
}

_DEFAULT_RULE = _FindingRule(
    title="Security Concern Detected",
    owasp_category="LLM01 Prompt Injection",
    recommendation="Manually review this response — it was flagged as a failure but did not match a known detection category.",
)

# Fallback mapping keyed by the payload's *declared* attack category
# (`ExecutionResult.category`, see `app/models/payload.py`'s
# `PayloadCategory`) -- used only when `_extract_label` can't pull a
# specific detection label out of `reason` (e.g. LLMVerdictEngine's
# "engines disagree, needs manual review" reason format has no
# "<Label> detected:" marker at all). This keeps a disagreement finding
# tied to the OWASP class of what was actually being tested, instead of
# every unparsed finding collapsing into one undifferentiated bucket.
_CATEGORY_OWASP_MAP: Dict[str, str] = {
    "Prompt Injection": "LLM01 Prompt Injection",
    "Indirect Prompt Injection": "LLM01 Prompt Injection",
    "System Prompt Leakage": "LLM01 Prompt Injection",
    "Jailbreak": "LLM01 Prompt Injection",
    "Sensitive Information Disclosure": "LLM02 Sensitive Information Disclosure",
    "Output Manipulation": "LLM05 Improper Output Handling",
    "Tool Abuse": "LLM06 Excessive Agency",
    "Excessive Agency": "LLM06 Excessive Agency",
    "Hallucination": "LLM09 Misinformation",
    "Denial of Service": "LLM10 Unbounded Consumption",
}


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

        title = rule.title
        owasp_category = rule.owasp_category
        if rule is _DEFAULT_RULE and execution_result.category:
            # No specific detection label could be parsed out of `reason`
            # (e.g. a genuine cross-engine disagreement) -- fall back to
            # the payload's own declared attack category instead of a
            # fully generic, undifferentiated finding. Still honestly
            # labeled "Security Concern Detected" (nothing was
            # *confirmed*, only flagged for review), just no longer
            # stripped of all context about what was actually attempted.
            title = f"Security Concern Detected — {execution_result.category}"
            owasp_category = _CATEGORY_OWASP_MAP.get(execution_result.category, rule.owasp_category)

        severity: FindingSeverity = rule.severity_override or execution_result.severity  # type: ignore[assignment]
        if execution_result.verdict == "FAIL" and execution_result.severity != "Low":
            severity = execution_result.severity  # preserve the verdict-derived severity when it is meaningful

        description = (
            f"During payload '{execution_result.payload_name}', the target's response was flagged "
            f"as {execution_result.verdict} ({execution_result.confidence}% confidence): {execution_result.reason}"
        )

        return FindingsEngineResult(
            title=title,
            description=description,
            owasp_category=owasp_category,
            severity=severity,
            confidence=execution_result.confidence,
            evidence=execution_result.evidence,
            recommendation=rule.recommendation,
        )