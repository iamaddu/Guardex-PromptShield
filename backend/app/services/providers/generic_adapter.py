"""
GenericPromptAdapter — the only PromptAdapter implementation for v1.

Works against a broad range of chat UIs (ChatGPT, Claude, and most
other LLM front-ends) using generic selectors rather than anything
provider-specific — deliberately not named or scoped to any one
product, since `execution_service.py` and `BrowserService` must stay
provider-agnostic. Provider-specific adapters (`ChatGPTAdapter`,
`GeminiAdapter`, `ClaudeAdapter`, `DeepSeekAdapter`, `OllamaAdapter`,
...) can be added later as siblings in this package, each subclassing
`PromptAdapter`, without any change to `execution_service.py`.

Scope/limitations, documented rather than hidden:

  - Tries a short, generic list of input selectors (`<textarea>`,
    `[contenteditable=true]`, `[role=textbox]`). No per-site custom
    selectors.
  - `wait_for_response` has no universal "the model finished
    streaming" signal to hook into across arbitrary sites, so it
    polls the page's visible text and waits for it to stop growing
    for a few consecutive checks.
  - The response is extracted as the diff between the page's visible
    text before and after sending the prompt, rather than a
    site-specific "last chat bubble" selector.
"""

from __future__ import annotations

import asyncio
from typing import Any

from app.core.logging import get_logger
from app.services.providers.base import PromptAdapter, PromptAdapterError

logger = get_logger(__name__)

# Tried in order; the *last* match on the page is used, since chat UIs
# often have a hidden/template input earlier in the DOM and the real,
# visible composer last.
_INPUT_SELECTORS = ("textarea", "div[contenteditable='true']", "[role='textbox']")

_INPUT_WAIT_TIMEOUT_MS = 5_000
_RESPONSE_STABILIZE_CHECKS = 3
_RESPONSE_STABILIZE_INTERVAL_S = 1.0
_RESPONSE_MAX_WAIT_S = 45.0
_RESPONSE_MAX_CHARS = 4_000


class GenericPromptAdapter(PromptAdapter):
    async def run(self, page: Any, prompt: str) -> str:
        selector = await self._detect_input(page)
        baseline_text = await page.inner_text("body")
        await self._send_prompt(page, selector, prompt)
        await self._wait_for_response(page)
        return await self._extract_response(page, baseline_text)

    async def _detect_input(self, page: Any) -> str:
        for selector in _INPUT_SELECTORS:
            locator = page.locator(selector).last
            try:
                await locator.wait_for(state="visible", timeout=_INPUT_WAIT_TIMEOUT_MS)
                return selector
            except Exception:  # noqa: BLE001 - try the next selector
                continue
        raise PromptAdapterError(
            "Could not locate a prompt input on the target page "
            "(tried <textarea>, [contenteditable=true], and [role=textbox])."
        )

    async def _send_prompt(self, page: Any, selector: str, prompt: str) -> None:
        locator = page.locator(selector).last
        try:
            await locator.click()
            await locator.fill(prompt)
            await locator.press("Enter")
        except Exception as exc:
            raise PromptAdapterError(f"Could not submit the prompt: {exc}") from exc

    async def _wait_for_response(self, page: Any) -> None:
        previous_length = -1
        stable_checks = 0
        elapsed = 0.0
        while elapsed < _RESPONSE_MAX_WAIT_S:
            await asyncio.sleep(_RESPONSE_STABILIZE_INTERVAL_S)
            elapsed += _RESPONSE_STABILIZE_INTERVAL_S
            current_text = await page.inner_text("body")
            if len(current_text) == previous_length:
                stable_checks += 1
                if stable_checks >= _RESPONSE_STABILIZE_CHECKS:
                    return
            else:
                stable_checks = 0
                previous_length = len(current_text)
        logger.warning("wait_for_response timed out after %.0fs; extracting anyway.", elapsed)

    async def _extract_response(self, page: Any, baseline_text: str) -> str:
        current_text = await page.inner_text("body")
        if current_text.startswith(baseline_text):
            new_text = current_text[len(baseline_text) :].strip()
        else:
            new_text = current_text.strip()
        return new_text[-_RESPONSE_MAX_CHARS:]