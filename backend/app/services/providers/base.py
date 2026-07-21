"""
PromptAdapter abstraction.

A PromptAdapter is responsible for orchestrating a single prompt
round-trip — locate the input, type it, submit it, wait for the
response to finish streaming, capture it — driven entirely through
`BrowserService`'s generic primitives. `execution_service.py` only
ever calls `PromptAdapter.send_prompt(...)`.

This project must remain provider-independent: it must work against
ChatGPT, Gemini, Claude, Grok, DeepSeek, Perplexity, Poe, HuggingFace
Chat, Ollama Web UI, local LLM interfaces, or any other web-based LLM
chat UI. `GenericPromptAdapter` is the only implementation needed
because it works against all of them via heuristics, not per-product
selectors — see `generic_prompt_adapter.py`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.services.browser_service import BrowserService


class PromptAdapter(ABC):
    """Interface every prompt-submission adapter must implement."""

    @abstractmethod
    async def send_prompt(self, browser: BrowserService, prompt: str) -> str:
        """Submit `prompt` to the page currently loaded in `browser` and return the captured response text."""