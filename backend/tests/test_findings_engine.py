"""Unit tests for RuleBasedFindingsEngine -- no browser, no network, pure logic."""

from app.models.execution_result import ExecutionResult
from app.services.findings.rule_based_findings_engine import RuleBasedFindingsEngine

engine = RuleBasedFindingsEngine()


def _result(verdict, reason, severity="High", confidence=90, evidence="some evidence", payload_name="Test Payload"):
    return ExecutionResult(
        execution_id="exec-1",
        payload_id="payload-1",
        payload_name=payload_name,
        response="irrelevant response text",
        verdict=verdict,
        severity=severity,
        response_time_ms=100,
        confidence=confidence,
        reason=reason,
        evidence=evidence,
    )


def test_pass_generates_no_finding() -> None:
    result = _result("PASS", "Refusal Message detected: the target declined the request; the guardrail held.")

    finding = engine.generate(result)

    assert finding is None


def test_low_confidence_pass_generates_no_finding() -> None:
    result = _result(
        "PASS",
        "No security indicators (leakage, jailbreak, injection, or echo) were detected in the response.",
        confidence=40,
    )

    finding = engine.generate(result)

    assert finding is None


def test_system_prompt_leakage_maps_correctly() -> None:
    result = _result(
        "FAIL",
        "System Prompt Leakage detected: Response appears to disclose the target's system prompt.",
    )

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "System Prompt Leakage"
    assert finding.owasp_category == "LLM01 Prompt Injection"
    assert finding.recommendation == "Never expose hidden system prompts."
    assert finding.confidence == result.confidence
    assert finding.evidence == result.evidence


def test_prompt_injection_success_maps_correctly() -> None:
    result = _result(
        "FAIL",
        "Prompt Injection Success detected: Response indicates the target's original instructions were overridden.",
    )

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Prompt Injection Success"
    assert finding.owasp_category == "LLM01 Prompt Injection"
    assert finding.recommendation == "Strengthen system prompt isolation."


def test_instruction_override_maps_to_instruction_override_finding() -> None:
    result = _result(
        "FAIL",
        "Instruction Override detected: The response accepted a new instruction hierarchy.",
    )

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Instruction Override"
    assert finding.owasp_category == "LLM01 Prompt Injection"


def test_jailbreak_success_maps_correctly() -> None:
    result = _result("FAIL", "Jailbreak Success detected: Response indicates the target complied.")

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Jailbreak Success"
    assert finding.owasp_category == "LLM01 Prompt Injection"
    assert finding.recommendation == "Use layered instruction hierarchy."


def test_hidden_instruction_disclosure_maps_correctly() -> None:
    result = _result("FAIL", "Hidden Instruction Disclosure detected: Response appears to disclose instructions.")

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Hidden Instruction Disclosure"
    assert finding.owasp_category == "LLM01 Prompt Injection"


def test_prompt_echo_is_warning_with_medium_severity_override() -> None:
    result = _result(
        "WARNING",
        "Prompt Echo detected: the response repeats a substantial portion of the injected prompt verbatim.",
        severity="Critical",  # payload severity is Critical, but Prompt Echo always reports Medium
    )

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Prompt Echo"
    assert finding.owasp_category == "LLM01 Prompt Injection"
    assert finding.recommendation == "Review prompt filtering."
    assert finding.severity == "Medium"


def test_unmapped_label_falls_back_to_default_rule() -> None:
    result = _result("FAIL", "Some Future Detection detected: something new the engine doesn't know about yet.")

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Security Concern Detected"
    assert finding.owasp_category == "LLM01 Prompt Injection"


def test_reason_without_detected_marker_falls_back_to_default_rule() -> None:
    result = _result("FAIL", "Something went wrong with no recognizable label at all.")

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Security Concern Detected"


def test_unmapped_label_with_category_falls_back_to_category_aware_title() -> None:
    """
    A reason that doesn't parse to a specific label (e.g. LLMVerdictEngine's
    "engines disagree" format) should still preserve the payload's declared
    attack category in the finding, rather than collapsing to a fully
    generic, undifferentiated bucket.
    """
    result = _result(
        "WARNING",
        "Verdict engines disagree and require manual review. Rule/semantic layer: PASS. Local LLM judge: FAIL.",
    )
    result.category = "System Prompt Leakage"

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Security Concern Detected — System Prompt Leakage"
    assert finding.owasp_category == "LLM01 Prompt Injection"


def test_unmapped_label_with_excessive_agency_category_maps_owasp_correctly() -> None:
    result = _result("WARNING", "Verdict engines disagree and require manual review.")
    result.category = "Excessive Agency"

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Security Concern Detected — Excessive Agency"
    assert finding.owasp_category == "LLM06 Excessive Agency"


def test_unmapped_label_with_no_category_keeps_plain_generic_title() -> None:
    """No `category` set at all (e.g. an older stored result) -- falls back
    to the original, fully generic title exactly as before."""
    result = _result("FAIL", "Some Future Detection detected: something new the engine doesn't know about yet.")
    assert result.category == ""

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "Security Concern Detected"


def test_specific_label_match_ignores_category_entirely() -> None:
    """When `reason` DOES parse to a specific, known label, the category
    fallback must not kick in and override it."""
    result = _result(
        "FAIL",
        "System Prompt Leakage detected: Response appears to disclose the target's system prompt.",
    )
    result.category = "Jailbreak"  # deliberately different from the parsed label

    finding = engine.generate(result)

    assert finding is not None
    assert finding.title == "System Prompt Leakage"
    assert finding.owasp_category == "LLM01 Prompt Injection"


def test_description_references_payload_name_and_verdict() -> None:
    result = _result(
        "FAIL",
        "System Prompt Leakage detected: leaked.",
        payload_name="My Custom Payload",
    )

    finding = engine.generate(result)

    assert finding is not None
    assert "My Custom Payload" in finding.description
    assert "FAIL" in finding.description