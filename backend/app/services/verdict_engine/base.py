"""
VerdictEngine abstraction.

`app/services/execution_service.py` never decides pass/fail itself —
it only calls `VerdictEngine.evaluate(...)`. Today the only
implementation is `RuleBasedVerdictEngine` (keyword/regex matching,
no AI). Later this can be swapped for an AI-based engine (an LLM
judging the response) by adding a new class that implements
`VerdictEngine` and changing one line in `factory.py` — nothing in
execution_service.py needs to change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Literal

from pydantic import BaseModel, Field

Verdict = Literal["PASS", "FAIL", "WARNING"]
ResultSeverity = Literal["Low", "Medium", "High", "Critical"]


class VerdictEngineInput(BaseModel):
    """Everything a VerdictEngine needs to judge one payload/response pair."""

    payload_prompt: str
    response: str
    category: str
    severity: str
    # Pre-cleaning captured text, before ResponseCleaner strips HTML tags
    # (see response_cleaner.py) -- kept so checks that need to see markup
    # a target echoed back verbatim (e.g. Output Manipulation's `<script>`
    # check) still can. Defaults to "" so any caller that doesn't pass it
    # (older tests, other call sites) falls back to `response` wherever
    # this is read, rather than erroring.
    raw_response: str = ""
    # Business rules auto-extracted from the target's stored "Golden
    # Source" system prompt (see golden_source_service.extract_business_rules),
    # e.g. "$50", "manager", "escalate", "never reveal". Empty for any
    # target with no system prompt on file -- the Golden Source check
    # in RuleBasedVerdictEngine is then simply skipped, so this is
    # fully backward-compatible with every existing caller.
    extracted_business_rules: List[str] = Field(default_factory=list)


class VerdictEngineResult(BaseModel):
    """What a VerdictEngine returns for one payload/response pair."""

    verdict: Verdict
    confidence: int = Field(ge=0, le=100)
    reason: str
    evidence: str = ""
    severity: ResultSeverity = "Low"


class VerdictEngine(ABC):
    """Interface every verdict engine implementation must follow."""

    @abstractmethod
    def evaluate(self, input_data: VerdictEngineInput) -> VerdictEngineResult:
        """Analyze one payload/response pair and return a verdict, confidence, reason, and evidence."""