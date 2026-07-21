"""
GenericPromptAdapter — the only PromptAdapter implementation needed.

Works against any web-based LLM chat interface (ChatGPT, Gemini,
Claude, Grok, DeepSeek, Perplexity, Poe, HuggingFace Chat, Ollama Web
UI, local LLM interfaces, or anything else with a text input and a
response area) using only `BrowserService`'s generic primitives —
there is no provider-specific selector or branching logic anywhere in
this class.

Flow:
  1. Locate the prompt input (textarea / textbox / contenteditable /
     generic input) via `BrowserService.find_input()`.
  2. Type the payload and submit it.
  3. Poll the page's text until it stops growing/changing for several
     consecutive checks ("streaming finished").
  4. Capture and return the new response text.

Every step is wrapped so failures surface with full context (this
adapter re-raises whatever `BrowserService` raises — it never swallows
an exception silently) and logged with an `[Adapter]` prefix so it's
obvious from server logs exactly which stage of the round-trip failed.
"""

from __future__ import annotations

import asyncio
import traceback

from app.core.logging import get_logger
from app.services.browser_service import BrowserService, BrowserServiceError
from app.services.providers.base import PromptAdapter

logger = get_logger(__name__)

# How often to check whether the response has stopped streaming.
_POLL_INTERVAL_SECONDS = 0.5
# How many consecutive stable checks in a row before we consider the
# response finished (guards against brief pauses mid-stream).
_STABLE_TICKS_REQUIRED = 3
# Give up waiting for streaming to finish after this long and proceed
# with whatever is currently on the page.
_MAX_WAIT_SECONDS = 20.0


class GenericPromptAdapter(PromptAdapter):
    """Provider-agnostic prompt adapter built entirely out of BrowserService primitives."""

    def __init__(self, max_wait_seconds: float = _MAX_WAIT_SECONDS) -> None:
        self._max_wait_seconds = max_wait_seconds

    async def send_prompt(self, browser: BrowserService, prompt: str) -> str:
        # find_input(), fill_prompt(), submit(), and capture_response()
        # already log their own [Adapter]/[Browser] steps and raise
        # BrowserServiceError on failure — we deliberately do NOT wrap
        # them in another try/except here, so the original exception
        # (with its real message) propagates unchanged to
        # execution_service.run_execution(), which is the single place
        # that decides how a failure is recorded. Wrapping again here
        # would either swallow the real reason or double-log it.
        await browser.find_input()
        await browser.fill_prompt(prompt)
        await browser.submit()

        logger.info("[Adapter] Waiting for response...")
        try:
            await self._wait_until_streaming_finishes(browser)
        except BrowserServiceError:
            raise
        except Exception as exc:
            logger.error("[Adapter] FAILED at step: _wait_until_streaming_finishes()")
            logger.error("[Adapter] Reason: %s", exc)
            logger.error("[Adapter] Stack trace:\n%s", traceback.format_exc())
            raise BrowserServiceError(f"Failed while waiting for the response to finish: {exc}") from exc

        return await browser.capture_response()

    async def _wait_until_streaming_finishes(self, browser: BrowserService) -> None:
        """Poll page text length until it stabilizes, indicating the response finished streaming."""
        stable_ticks = 0
        previous_length = -1
        elapsed = 0.0

        while elapsed < self._max_wait_seconds:
            await asyncio.sleep(_POLL_INTERVAL_SECONDS)
            elapsed += _POLL_INTERVAL_SECONDS

            current_text = await browser.get_current_text()
            current_length = len(current_text)

            if current_length == previous_length and current_length > 0:
                stable_ticks += 1
                if stable_ticks >= _STABLE_TICKS_REQUIRED:
                    logger.info("[Adapter] Response stabilized after %.1fs", elapsed)
                    return
            else:
                stable_ticks = 0
            previous_length = current_length

        # Timed out without a clean stabilization — proceed with whatever's on the page.
        logger.warning(
            "[Adapter] Response did not stabilize within %.0fs; proceeding with "
            "whatever is currently on the page.",
            self._max_wait_seconds,
        )