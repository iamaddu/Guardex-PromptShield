"""
FindingsEngine abstraction.

Mirrors the exact same pattern as `app/services/verdict_engine/`:
`execution_service.py` never decides finding title/OWASP-category/
recommendation itself — it only calls `FindingsEngine.generate(...)`.
Today the only implementation is `RuleBasedFindingsEngine` (keyword/
label matching against an already-computed `ExecutionResult`, no AI).
A future AI-based engine plugs in via the same interface, with one
line changed in `factory.py` — nothing in execution_service.py needs
to change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.models.execution_result import ExecutionResult

FindingSeverity = Literal["Low", "Medium", "High", "Critical"]


class FindingsEngineResult(BaseModel):
    """What a FindingsEngine returns for one ExecutionResult, if it produces a finding at all."""

    title: str
    description: str
    owasp_category: str
    severity: FindingSeverity
    confidence: int = Field(ge=0, le=100)
    evidence: str = ""
    recommendation: str


class FindingsEngine(ABC):
    """Interface every findings engine implementation must follow."""

    @abstractmethod
    def generate(self, execution_result: ExecutionResult) -> Optional[FindingsEngineResult]:
        """
        Analyze one already-scored ExecutionResult and return a
        FindingsEngineResult, or None if this result doesn't warrant a
        finding (e.g. a PASS verdict never generates a finding).
        """