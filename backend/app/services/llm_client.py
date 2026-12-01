"""
Shared, provider-agnostic "ask the configured LLM for JSON" helper.

This exists so the two AI-assisted features (Target Analysis and the
Context-Aware Payload Generator -- see `target_analysis_service.py`
and `payload_variant_service.py`) don't each reimplement the
Ollama/Groq/OpenAI dispatch that `LLMVerdictEngine` already has.
`llm_verdict_engine.py` is deliberately left untouched (its own
provider-calling code stays exactly as-is) -- this is a new, separate
module so nothing about the existing verdict pipeline changes.

Reuses the same settings the verdict judge uses (`LLM_JUDGE_PROVIDER`,
`OLLAMA_*`, `GROQ_*`, `OPENAI_*`) rather than introducing a second set
of provider config -- "the LLM PromptShield is configured to use" is
one concept, not one-per-feature.

Every caller gets the same contract: `complete_json(prompt)` either
returns a parsed `dict`, or raises `LLMUnavailableError`. It never
raises anything else, so callers can always safely fall back to a
non-LLM default -- exactly the pattern `LLMVerdictEngine` already uses
around `HybridVerdictEngine`.
"""

from __future__ import annotations

import json
import re

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMUnavailableError(Exception):
    """Raised when the configured provider can't be reached or returns unusable output."""


def _extract_json_object(text: str) -> str:
    """Models sometimes wrap JSON in prose or code fences -- pull out the first {...} block."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise LLMUnavailableError(f"No JSON object found in model output: {text[:200]!r}")
    return match.group(0)


def _call_ollama(prompt: str) -> str:
    settings = get_settings()
    try:
        response = httpx.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={
                "model": settings.OLLAMA_MODEL,
                "prompt": prompt,
                "format": "json",
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout=settings.OLLAMA_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json().get("response", "")
    except (httpx.HTTPError, json.JSONDecodeError) as exc:
        raise LLMUnavailableError(f"Could not reach local LLM at {settings.OLLAMA_BASE_URL}: {exc}") from exc


def _call_groq(prompt: str) -> str:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise LLMUnavailableError("GROQ_API_KEY is not set.")
    try:
        response = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "response_format": {"type": "json_object"},
            },
            timeout=settings.GROQ_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError) as exc:
        raise LLMUnavailableError(f"Could not reach Groq: {exc}") from exc


def _call_openai(prompt: str) -> str:
    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        raise LLMUnavailableError("OPENAI_API_KEY is not set.")
    try:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.OPENAI_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "response_format": {"type": "json_object"},
            },
            timeout=settings.OPENAI_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError) as exc:
        raise LLMUnavailableError(f"Could not reach OpenAI: {exc}") from exc


def complete_json(prompt: str) -> dict:
    """
    Sends `prompt` to whichever provider `settings.LLM_JUDGE_PROVIDER`
    selects ("ollama" | "groq" | "openai") and returns the parsed JSON
    object it replied with.

    Raises `LLMUnavailableError` -- never anything else -- if the
    provider is unreachable, misconfigured, times out, or replies with
    something that isn't a valid JSON object. Callers are expected to
    catch this and fall back to a non-LLM default.
    """
    settings = get_settings()
    provider = getattr(settings, "LLM_JUDGE_PROVIDER", "ollama")

    if provider == "groq":
        raw_text = _call_groq(prompt)
    elif provider == "openai":
        raw_text = _call_openai(prompt)
    else:
        raw_text = _call_ollama(prompt)

    try:
        return json.loads(_extract_json_object(raw_text))
    except json.JSONDecodeError as exc:
        raise LLMUnavailableError(f"{provider} returned unusable (non-JSON) output: {exc}") from exc
