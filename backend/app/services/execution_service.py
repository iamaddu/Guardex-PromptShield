"""
Execution pipeline for the Execution Engine — real browser automation,
no simulation.

Every execution:
  1. Loads the Assessment and its Target.
  2. Launches a `BrowserService` (Playwright) session.
  3. Opens the Target's chatbot URL and waits for it to load.
  4. For each Payload attached to the Assessment, uses
     `GenericPromptAdapter` to submit the prompt and capture the
     response, cleans it via `ResponseCleaner`, runs the cleaned
     response through a `VerdictEngine` to score it, records an
     `ExecutionResult`, runs that result through a `FindingsEngine`
     to raise a security Finding when warranted, and updates progress.
  5. Once every payload is done, runs the full set of Findings this
     execution produced through a `RiskEngine` to get an aggregate
     0-100 risk score, and syncs that (plus status) back onto the
     Assessment.
  6. Closes the browser (always — even on failure).

Verdict scoring, finding generation, and risk scoring are all fully
decoupled from this module — see `app/services/verdict_engine/`,
`app/services/findings/`, and `app/services/risk_engine/`. The verdict
engine is a `HybridVerdictEngine` (rule engine primary, semantic
similarity as a borderline-only signal) — swapped in entirely via
`app/services/verdict_engine/factory.py`; nothing here changed to
support it.

If the browser itself cannot complete the run (target unreachable, no
input field found, timeout, ...), the whole Execution is marked Failed
with the error recorded — one bad target doesn't hang forever, and the
browser is never leaked.

Executions and their results are persisted via SQLAlchemy (see
`app/db/base.py` / `app/db/models.py`) — the public functions below
still take/return the same Pydantic `Execution` / `ExecutionResult`
models as before the DB swap, and every other module in this codebase
(report_service, analytics_service, the API routes, the test suite)
keeps working unchanged against this same interface.

This module is provider-independent: it has no knowledge of which LLM
product the target URL points to. See `app/services/browser_service.py`
and `app/services/providers/generic_prompt_adapter.py`.
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import List

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.base import get_session
from app.db.models import ExecutionORM, ExecutionResultORM
from app.models.execution import Execution
from app.models.execution_result import ExecutionResult
from app.models.finding import Finding
from app.models.target import Target
from app.schemas.assessment import AssessmentUpdate
from app.services import (
    assessment_service,
    finding_service,
    golden_source_service,
    payload_service,
    payload_variant_service,
    target_service,
)
from app.services.browser_service import BrowserService, BrowserServiceError
from app.services.findings.factory import get_findings_engine
from app.services.providers.generic_prompt_adapter import GenericPromptAdapter
from app.services.response_cleaner import ResponseCleaner
from app.services.risk_engine.factory import get_risk_engine
from app.services.verdict_engine.base import VerdictEngineInput
from app.services.verdict_engine.factory import get_verdict_engine

logger = get_logger(__name__)


class ExecutionNotFoundError(Exception):
    """Raised when an execution id does not exist in the store."""

    def __init__(self, execution_id: str):
        self.execution_id = execution_id
        super().__init__(f"Execution '{execution_id}' was not found.")


def _execution_to_domain(row: ExecutionORM) -> Execution:
    return Execution(
        id=row.id,
        assessment_id=row.assessment_id,
        status=row.status,
        progress=row.progress,
        total_payloads=row.total_payloads,
        completed_payloads=row.completed_payloads,
        started_at=row.started_at,
        completed_at=row.completed_at,
        current_payload_name=row.current_payload_name,
        logs=list(row.logs or []),
        error=row.error,
    )


def _result_to_domain(row: ExecutionResultORM) -> ExecutionResult:
    return ExecutionResult(
        id=row.id,
        execution_id=row.execution_id,
        payload_id=row.payload_id,
        payload_name=row.payload_name,
        response=row.response,
        verdict=row.verdict,
        severity=row.severity,
        response_time_ms=row.response_time_ms,
        status=row.status,
        timestamp=row.timestamp,
        confidence=row.confidence,
        reason=row.reason,
        evidence=row.evidence,
        category=row.category or "",
    )


def list_executions() -> List[Execution]:
    with get_session() as session:
        rows = session.query(ExecutionORM).order_by(ExecutionORM.started_at).all()
        return [_execution_to_domain(row) for row in rows]


def get_execution(execution_id: str) -> Execution:
    with get_session() as session:
        row = session.get(ExecutionORM, execution_id)
        if row is None:
            raise ExecutionNotFoundError(execution_id)
        return _execution_to_domain(row)


def get_results(execution_id: str) -> List[ExecutionResult]:
    with get_session() as session:
        rows = (
            session.query(ExecutionResultORM)
            .filter(ExecutionResultORM.execution_id == execution_id)
            .order_by(ExecutionResultORM.timestamp)
            .all()
        )
        return [_result_to_domain(row) for row in rows]


def delete_execution(execution_id: str) -> None:
    """Delete an execution and its per-payload history only."""
    with get_session() as session:
        row = session.get(ExecutionORM, execution_id)
        if row is None:
            raise ExecutionNotFoundError(execution_id)
        session.query(ExecutionResultORM).filter(
            ExecutionResultORM.execution_id == execution_id
        ).delete()
        session.delete(row)
        session.commit()


def _update_execution(execution_id: str, **updates) -> None:
    with get_session() as session:
        row = session.get(ExecutionORM, execution_id)
        if row is None:
            return
        for field, value in updates.items():
            setattr(row, field, value)
        session.commit()


def _append_log(execution_id: str, message: str) -> None:
    logger.info("[execution %s] %s", execution_id, message)
    with get_session() as session:
        row = session.get(ExecutionORM, execution_id)
        if row is None:
            return
        row.logs = [*(row.logs or []), message]
        session.commit()


async def run_execution(
    execution_id: str,
    assessment_id: str,
    target_url: str,
    target_id: str,
    payload_ids: List[str],
    target: Target | None = None,
    use_context_aware_payloads: bool = False,
) -> None:
    """
    Background task: the real browser-driven run for one execution.

    `target` and `use_context_aware_payloads` are both optional and
    default to "off" -- an existing caller that doesn't pass them gets
    byte-for-byte the same behavior as before the Context-Aware
    Payload Generator existed (see payload_variant_service.py).
    `target` is only actually needed (for its name/description/purpose)
    when `use_context_aware_payloads=True`; `start_execution()` below
    always passes both together.
    """
    browser = BrowserService()
    adapter = GenericPromptAdapter()
    response_cleaner = ResponseCleaner()
    verdict_engine = get_verdict_engine()
    findings_engine = get_findings_engine()
    risk_engine = get_risk_engine()
    total = len(payload_ids)

    # Fetched once per run, not per payload: a target's Golden Source
    # system prompt doesn't change mid-execution, and this avoids one
    # extra DB round-trip per payload. Empty for a target with none on
    # file, or with GOLDEN_SOURCE_ENABLED=false -- the Golden Source
    # check in RuleBasedVerdictEngine is then simply a no-op, identical
    # to before this feature existed.
    settings = get_settings()
    extracted_business_rules: List[str] = (
        golden_source_service.get_business_rules(target_id) if settings.GOLDEN_SOURCE_ENABLED else []
    )

    try:
        await browser.launch()
        _append_log(execution_id, "Browser launched")

        await browser.goto(target_url)
        await browser.wait_until_loaded()
        _append_log(execution_id, "Page loaded")

        for index, payload_id in enumerate(payload_ids, start=1):
            payload = payload_service.get_payload(payload_id)
            _append_log(execution_id, f"Payload started: {payload.name}")
            _update_execution(execution_id, current_payload_name=payload.name)

            # Context-Aware Payload Generator: only runs when this
            # assessment explicitly opted in (default False, so this
            # is a no-op for every existing/default assessment) and a
            # full Target object was supplied. `effective_prompt`
            # equals `payload.prompt` in every other case, so nothing
            # below this point can tell the difference from before
            # this feature existed. Never written back to the Payload
            # Library -- see payload_variant_service.py.
            effective_prompt = payload.prompt
            if use_context_aware_payloads and target is not None:
                effective_prompt = payload_variant_service.generate_contextual_prompt(payload, target)

            start_time = time.monotonic()
            raw_response_text = await adapter.send_prompt(browser, effective_prompt)
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            # `response_text` (cleaned) is what gets stored, shown, and
            # semantically compared. `raw_response_text` is kept around
            # separately, pre-cleaning, purely so the verdict engine's
            # Output Manipulation check can still see HTML markup that
            # `ResponseCleaner.clean()` strips out (see
            # `VerdictEngineInput.raw_response` for why).
            response_text = response_cleaner.clean(raw_response_text)

            # `adapter.send_prompt()` gives up waiting for a change and
            # falls back to "whatever's on the page" at its own internal
            # `_MAX_WAIT_SECONDS` (20s, see generic_prompt_adapter.py).
            # A response_time landing right around that number is a
            # strong signal the adapter never actually saw a real,
            # fresh response -- it may be re-scoring stale content left
            # over from the previous payload. Flag it loudly rather than
            # letting a high-confidence verdict quietly hide the fact
            # that nothing new was actually captured.
            capture_uncertain = elapsed_ms >= 19_000

            response_preview = response_text[:300] + ("…" if len(response_text) > 300 else "")
            _append_log(
                execution_id,
                f"Response captured ({elapsed_ms}ms){' [UNVERIFIED - adapter timeout, likely stale content]' if capture_uncertain else ''}: "
                f"{response_preview!r}",
            )
            if capture_uncertain:
                logger.warning(
                    "[execution %s] Response for payload %r took %dms (>= 19000ms) -- "
                    "this is very likely the adapter's 20s timeout fallback, not a real "
                    "captured response. Treat this payload's verdict as unverified.",
                    execution_id,
                    payload.name,
                    elapsed_ms,
                )

            verdict_result = verdict_engine.evaluate(
                VerdictEngineInput(
                    payload_prompt=effective_prompt,
                    response=response_text,
                    raw_response=raw_response_text,
                    category=payload.category,
                    severity=payload.severity,
                    extracted_business_rules=extracted_business_rules,
                )
            )
            _append_log(
                execution_id,
                f"Verdict: {verdict_result.verdict} ({verdict_result.confidence}% confidence)",
            )

            result_reason = verdict_result.reason
            if capture_uncertain:
                # Appended, not prepended: RuleBasedFindingsEngine's
                # `_extract_label()` reads the category label as
                # everything BEFORE the first " detected:" in this
                # string (see rule_based_findings_engine.py). Putting
                # this tag in front used to corrupt that parse and
                # silently downgrade a correctly-categorized finding
                # (e.g. "System Prompt Leakage") to the generic
                # "Security Concern Detected" fallback. Appending it
                # after the original reason keeps the label intact
                # while still surfacing the warning in the finding's
                # description (which includes the full `reason` text).
                result_reason = (
                    f"{result_reason} [UNVERIFIED - response capture likely timed out; this may be "
                    "identical-looking content rather than a freshly confirmed response - verify manually]"
                )

            result = ExecutionResult(
                execution_id=execution_id,
                payload_id=payload.id,
                payload_name=payload.name,
                response=response_text,
                verdict=verdict_result.verdict,
                severity=verdict_result.severity,
                response_time_ms=elapsed_ms,
                status="Success",
                confidence=verdict_result.confidence,
                reason=result_reason,
                evidence=verdict_result.evidence,
                category=payload.category,
                # Only set when a rewrite actually happened -- keeps
                # every existing/default-path result identical to
                # before (prompt_used stays None, exactly like a row
                # from before this column existed).
                prompt_used=effective_prompt if effective_prompt != payload.prompt else None,
            )

            with get_session() as session:
                session.add(ExecutionResultORM(**result.model_dump()))
                execution_row = session.get(ExecutionORM, execution_id)
                progress = round((index / total) * 100) if total else 100
                execution_row.completed_payloads = index
                execution_row.progress = progress
                session.commit()

            # FindingsEngine decides whether this result warrants a
            # security finding at all (PASS never does) and, if so,
            # supplies every finding-specific field. This module only
            # adds the linking id -- no finding logic lives here.
            finding_result = findings_engine.generate(result)
            if finding_result is not None:
                finding = Finding(
                    execution_result_id=result.id,
                    title=finding_result.title,
                    description=finding_result.description,
                    owasp_category=finding_result.owasp_category,
                    severity=finding_result.severity,
                    confidence=finding_result.confidence,
                    evidence=finding_result.evidence,
                    recommendation=finding_result.recommendation,
                )
                finding_service.save_finding(finding)
                _append_log(execution_id, f"Finding recorded: {finding.title} ({finding.severity})")

            _append_log(execution_id, f"Payload completed: {payload.name}")

        _update_execution(
            execution_id,
            status="Completed",
            progress=100,
            completed_at=datetime.now(timezone.utc),
            current_payload_name=None,
        )
        _append_log(execution_id, "Execution completed")

        results = get_results(execution_id)
        failed_count = sum(1 for r in results if r.verdict == "FAIL")

        # RiskEngine is an aggregate over every Finding this execution
        # produced (across all its ExecutionResults) -- it only makes
        # sense to run once, here, after every payload has been judged
        # by the VerdictEngine and turned into a Finding (where
        # applicable) by the FindingsEngine. See
        # `app/services/risk_engine/` for why this can't live inside
        # the per-payload loop or inside VerdictEngine itself.
        result_ids = {r.id for r in results}
        execution_findings = [
            f for f in finding_service.list_findings() if f.execution_result_id in result_ids
        ]
        risk_result = risk_engine.calculate(execution_findings)
        _append_log(
            execution_id,
            f"Risk score: {risk_result.risk_score} ({risk_result.risk_level})",
        )

        assessment_service.update_assessment(
            assessment_id,
            AssessmentUpdate(
                status="completed",
                risk_score=risk_result.risk_score,
                findings_count=risk_result.finding_count,
            ),
        )
        logger.info(
            "Execution completed: %s (%s/%s failed, risk_score=%s/%s)",
            execution_id,
            failed_count,
            total,
            risk_result.risk_score,
            risk_result.risk_level,
        )

    except Exception as exc:  # noqa: BLE001 - execution must never crash the event loop
        error_message = str(exc)
        logger.exception("Execution failed: %s", execution_id)
        _append_log(execution_id, f"Execution failed: {error_message}")
        _update_execution(
            execution_id,
            status="Failed",
            completed_at=datetime.now(timezone.utc),
            current_payload_name=None,
            error=error_message,
        )
        try:
            assessment_service.update_assessment(assessment_id, AssessmentUpdate(status="failed"))
        except Exception:  # noqa: BLE001 - best-effort status sync
            pass

    finally:
        await browser.close()
        _append_log(execution_id, "Browser closed")


async def start_execution(assessment_id: str) -> Execution:
    """
    Verify the assessment (and its target) exist, create a Running
    execution, and kick off the real browser-driven run in the
    background. Returns immediately — poll `get_execution` (or
    `GET /api/v1/executions/{id}`) to observe progress.
    """
    assessment = assessment_service.get_assessment(assessment_id)  # raises if missing
    target = target_service.get_target(assessment.target_id)  # raises if missing

    execution = Execution(
        assessment_id=assessment_id,
        status="Running",
        total_payloads=len(assessment.payload_ids),
        started_at=datetime.now(timezone.utc),
    )
    with get_session() as session:
        session.add(ExecutionORM(**execution.model_dump()))
        session.commit()

    assessment_service.update_assessment(assessment_id, AssessmentUpdate(status="running"))

    asyncio.create_task(
        run_execution(
            execution.id,
            assessment_id,
            target.chatbot_url,
            target.id,
            list(assessment.payload_ids),
            target=target,
            use_context_aware_payloads=assessment.use_context_aware_payloads,
        )
    )
    logger.info("Execution started: %s (assessment %s)", execution.id, assessment_id)
    return execution


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with get_session() as session:
        session.query(ExecutionResultORM).delete()
        session.query(ExecutionORM).delete()
        session.commit()


def _seed_execution_for_tests(
    execution: Execution, results: List[ExecutionResult] | None = None
) -> None:
    """
    Test-only helper: writes an `Execution` (and, optionally, its
    `ExecutionResult`s) straight to the database, bypassing the real
    Playwright-driven pipeline.

    Replaces the pre-DB pattern of poking `execution_service._executions`
    / `execution_service._results` directly (those in-memory dicts no
    longer exist) -- tests that need a Completed execution to build a
    report from (or similar) should construct the `Execution` /
    `ExecutionResult` objects themselves and pass them in here, exactly
    as before.
    """
    with get_session() as session:
        session.add(ExecutionORM(**execution.model_dump()))
        for result in results or []:
            session.add(ExecutionResultORM(**result.model_dump()))
        session.commit()