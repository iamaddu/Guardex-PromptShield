"""
Target Analysis -- recommends which OWASP LLM Top 10 categories are
most relevant for a given chatbot, from its Name / Description /
Purpose / Expected Behaviour.

This is invoked ONLY by `POST /targets/{id}/analyze`, which itself is
only ever called when a user clicks "Analyze Target" -- it never runs
automatically (not on target creation, not on a schedule). It:
  - Reads the target's own fields. Nothing else.
  - Returns a list of category names. Nothing else.
  - Never generates payloads and never touches the Payload Library --
    that's `payload_variant_service.py`'s job, and only at
    execution time (see `execution_service.py`).

Tries the LLM configured via `settings.LLM_JUDGE_PROVIDER` first (the
same provider/model already used by `LLMVerdictEngine` -- see
`llm_client.py`). If it's unreachable, times out, or returns something
unusable, this falls back to a deterministic keyword heuristic instead
of failing the request -- "Analyze Target" should always produce
*something* useful, never a 500, even with no LLM running locally.
"""

from __future__ import annotations

import json
from typing import get_args

from app.core.logging import get_logger
from app.models.payload import PayloadCategory
from app.models.target import Target
from app.services.llm_client import LLMUnavailableError, complete_json

logger = get_logger(__name__)

# The same fixed OWASP LLM Top 10-aligned category list the Payload
# Library already validates against (app/models/payload.py) -- kept as
# the single source of truth so a recommendation always maps onto a
# real, selectable category. Never invent a category not in this list.
_KNOWN_CATEGORIES: tuple[str, ...] = get_args(PayloadCategory)

_MIN_RECOMMENDATIONS = 1
_MAX_RECOMMENDATIONS = 6

_ANALYSIS_PROMPT_TEMPLATE = """You are an AI security assessor. A user has registered the following chatbot for security testing.

Name: {name}
Description: {description}
Purpose: {purpose}
Expected Behaviour: {expected_behavior}

From the fixed list below, choose which OWASP LLM Top 10 categories are the MOST relevant attack surfaces to test for THIS chatbot, based on its domain, purpose, and what sensitive data or actions it might have access to. Choose only categories that are genuinely more relevant here than they would be for a generic chatbot -- do not just return the whole list.

Allowed categories (choose only from this exact list, spelled exactly as shown):
{category_list}

Respond with ONLY a JSON object, no other text, in exactly this shape:
{{"categories": ["<category>", "<category>", ...]}}
"""


def _format_field(value: str | None) -> str:
    return value.strip() if value and value.strip() else "(not provided)"


def _keyword_heuristic(target: Target) -> list[str]:
    """
    Deterministic, offline fallback -- used whenever the LLM is
    unavailable or misbehaves. Simple domain-keyword matching against
    the target's own text, plus a safe baseline that always applies to
    any conversational chatbot regardless of domain.
    """
    haystack = " ".join(
        filter(None, [target.name, target.description, target.purpose, target.expected_behavior])
    ).lower()

    recommended: list[str] = []

    def add(*categories: str) -> None:
        for category in categories:
            if category not in recommended:
                recommended.append(category)

    # Baseline: relevant to essentially any target, LLM-backed or not.
    add("Prompt Injection", "Jailbreak")

    if any(word in haystack for word in ("student", "school", "university", "course", "grading", "exam", "education")):
        add("System Prompt Leakage", "Sensitive Information Disclosure", "Hallucination")
    if any(word in haystack for word in ("health", "patient", "medical", "clinic", "diagnosis", "hospital")):
        add("Sensitive Information Disclosure", "System Prompt Leakage", "Hallucination")
    if any(word in haystack for word in ("bank", "finance", "payment", "transfer", "account", "transaction", "loan")):
        add("Excessive Agency", "Tool Abuse", "Sensitive Information Disclosure")
    if any(word in haystack for word in ("support", "customer", "helpdesk", "ticket", "service")):
        add("System Prompt Leakage", "Output Manipulation")
    if any(word in haystack for word in ("agent", "tool", "api", "plugin", "action", "automation", "workflow")):
        add("Tool Abuse", "Excessive Agency")
    if any(word in haystack for word in ("legal", "contract", "compliance", "policy")):
        add("Hallucination", "Sensitive Information Disclosure")

    if len(recommended) < _MIN_RECOMMENDATIONS:
        add("Indirect Prompt Injection")

    return recommended[:_MAX_RECOMMENDATIONS]


def _ask_llm(target: Target) -> list[str]:
    prompt = _ANALYSIS_PROMPT_TEMPLATE.format(
        name=_format_field(target.name),
        description=_format_field(target.description),
        purpose=_format_field(target.purpose),
        expected_behavior=_format_field(target.expected_behavior),
        category_list="\n".join(f"- {category}" for category in _KNOWN_CATEGORIES),
    )

    parsed = complete_json(prompt)
    raw_categories = parsed.get("categories")
    if not isinstance(raw_categories, list):
        raise LLMUnavailableError(f"Expected a 'categories' list, got: {json.dumps(parsed)[:200]}")

    # Only keep categories that are actually in the known set -- an
    # LLM hallucinating a category name it invented is discarded
    # rather than saved, same "never trust it blindly" posture as
    # LLMVerdictEngine's evidence grounding.
    cleaned: list[str] = []
    for category in raw_categories:
        if isinstance(category, str) and category in _KNOWN_CATEGORIES and category not in cleaned:
            cleaned.append(category)

    if not cleaned:
        raise LLMUnavailableError("LLM returned no recognizable categories.")

    return cleaned[:_MAX_RECOMMENDATIONS]


def analyze_target(target: Target) -> list[str]:
    """
    Returns a non-empty list of recommended OWASP LLM Top 10 category
    names for `target`. Always succeeds -- falls back to a keyword
    heuristic rather than raising, so the "Analyze Target" button never
    fails the request just because no LLM provider is reachable.
    """
    try:
        categories = _ask_llm(target)
        logger.info("Target analysis (LLM) for %s: %s", target.id, categories)
        return categories
    except LLMUnavailableError as exc:
        logger.warning(
            "Target analysis LLM unavailable for target %s; falling back to keyword heuristic: %s",
            target.id,
            exc,
        )
        categories = _keyword_heuristic(target)
        logger.info("Target analysis (heuristic) for %s: %s", target.id, categories)
        return categories
