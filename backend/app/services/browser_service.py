"""
BrowserService — generic Playwright browser automation primitives.

Exposes only generic, provider-agnostic primitives: launch a browser,
navigate, wait for load, locate *a* prompt input, type into it, submit
it, and read page text. It has zero knowledge of any specific LLM
product's DOM — no ChatGPT selectors, no Gemini selectors, no
Claude/Grok/DeepSeek/Perplexity/Poe/HuggingFace/Ollama selectors,
nothing hardcoded to one provider. The "how do I actually talk to this
chat UI" orchestration (locate input, type, submit, wait for the
response to finish streaming, capture it) lives one layer up, in
`app/services/providers/generic_prompt_adapter.py`, built entirely out
of the primitives below.

Swapping Playwright for Selenium/Browserbase later means writing a new
class with this same method surface — nothing above this layer (the
providers package, execution_service) needs to change.

--------------------------------------------------------------------
Windows + Playwright + Uvicorn note
--------------------------------------------------------------------
On Windows, launching a browser goes through
`asyncio.create_subprocess_exec(...)` under the hood, which only the
**Proactor** event loop supports — the **Selector** loop raises
`NotImplementedError`. Uvicorn's own startup
(`Config.setup_event_loop()`, called from `Server.run()`) forces
`WindowsSelectorEventLoopPolicy` on Windows
(see `uvicorn/loops/asyncio.py`), and it does this *after* your app
module has already been imported — so setting the policy in
`main.py` doesn't help; uvicorn resets it right before serving starts,
and you can't change the policy of a loop that's already running.

Rather than fight uvicorn's loop, every Playwright call in this file
runs on a single dedicated background thread with its own Proactor
loop (`_run_on_playwright_loop` below), created once at import time.
Uvicorn's main loop is completely untouched and keeps handling HTTP
normally. On non-Windows platforms none of this machinery activates —
calls just run on the caller's current loop, exactly as before.
"""

from __future__ import annotations

import asyncio
import sys
import threading
from typing import Awaitable, Callable, Optional, TypeVar

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

try:
    from playwright.async_api import async_playwright

    _PLAYWRIGHT_IMPORT_ERROR: Optional[Exception] = None
except Exception as exc:  # pragma: no cover - exercised only when playwright isn't installed
    async_playwright = None  # type: ignore[assignment]
    _PLAYWRIGHT_IMPORT_ERROR = exc


class BrowserServiceError(Exception):
    """Raised when any BrowserService step fails (launch, navigation, no input found, timeout, ...)."""


# Prioritized, generic selectors tried in order to find a chat app's
# main prompt input. There is no universal selector across products —
# this deliberately covers broad patterns (textarea, contenteditable,
# ARIA textbox role, generic placeholder text) rather than any single
# provider's specific markup.
_INPUT_SELECTORS = [
    "textarea",
    "[contenteditable='true']",
    "[role='textbox']",
    "input[type='text']",
    "[placeholder*='Message' i]",
    "[placeholder*='Ask' i]",
    "[placeholder*='Send a message' i]",
    "[placeholder*='Type a message' i]",
    "[data-testid*='input']",
]

# Generic response-container selectors, checked before falling back to the
# whole-body diff. Deliberately provider-agnostic (test-id conventions and
# a couple of common class/id names) rather than anything site-specific.
_RESPONSE_CONTAINER_SELECTORS = [
    "#response",
    ".response",
    "[data-testid='response']",
    "[data-testid='ai-response']",
]

# Generic "Send" control selectors, tried in order as a fallback if
# pressing Enter doesn't visibly change the page. Ordered from most to
# least specific; the bare "button" is a last resort.
_SEND_BUTTON_SELECTORS = [
    "button[type='submit']",
    "[aria-label*='Send' i]",
    "[title*='Send' i]",
    "#sendBtn",
    "button",
]

_SEND_FALLBACK_DELAY_S = 0.5


# --- Windows-only dedicated Proactor loop (see module docstring) ---
_T = TypeVar("_T")
_IS_WINDOWS = sys.platform == "win32"

_playwright_loop: Optional[asyncio.AbstractEventLoop] = None
_playwright_loop_ready = threading.Event()


def _run_playwright_loop_forever() -> None:
    global _playwright_loop
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    _playwright_loop = loop
    _playwright_loop_ready.set()
    loop.run_forever()


if _IS_WINDOWS:
    threading.Thread(
        target=_run_playwright_loop_forever,
        name="playwright-proactor-loop",
        daemon=True,
    ).start()
    _playwright_loop_ready.wait()


async def _run_on_playwright_loop(factory: Callable[[], Awaitable[_T]]) -> _T:
    """
    Run the coroutine produced by `factory()` on the dedicated Proactor
    loop on Windows, or directly on the caller's current loop on every
    other platform (a no-op passthrough there).

    Takes a zero-arg factory (not a coroutine object directly) because
    a coroutine can only be awaited/scheduled once — wrapping creation
    in a factory lets each call build a fresh one.
    """
    if not _IS_WINDOWS:
        return await factory()
    assert _playwright_loop is not None
    future = asyncio.run_coroutine_threadsafe(factory(), _playwright_loop)
    return await asyncio.wrap_future(future)


class BrowserService:
    """Generic, provider-agnostic Playwright browser automation."""

    def __init__(
        self,
        headless: Optional[bool] = None,
        timeout_seconds: Optional[float] = None,
        input_selector_override: Optional[str] = None,
        response_selector_override: Optional[str] = None,
        send_button_selector_override: Optional[str] = None,
    ) -> None:
        """
        `*_override` params are this specific target's own CSS
        selectors (see `Target.input_selector` / `.response_selector` /
        `.send_button_selector`), each tried FIRST ahead of the generic
        heuristic lists below, falling back to those same generic lists
        if the override doesn't resolve on the page. Every override
        defaults to None -- when a Target has none set (true for every
        target that existed before these fields did), every method
        below runs through the exact same generic-only path it always
        has. This is purely an accuracy upgrade for a target whose UI
        the generic heuristics don't match; it is never a stricter
        requirement than what was there before.
        """
        if _PLAYWRIGHT_IMPORT_ERROR is not None:
            raise BrowserServiceError(
                "Playwright is not installed or its browsers haven't been downloaded. "
                "Run `pip install playwright` and `playwright install chromium`."
            ) from _PLAYWRIGHT_IMPORT_ERROR

        settings = get_settings()
        self._headless = settings.EXECUTION_HEADLESS if headless is None else headless
        self._timeout_ms = (timeout_seconds or settings.EXECUTION_TIMEOUT_SECONDS) * 1000
        self._input_selector_override = input_selector_override or None
        self._response_selector_override = response_selector_override or None
        self._send_button_selector_override = send_button_selector_override or None

        self._playwright = None
        self._browser = None
        self._page = None
        self._input_selector: Optional[str] = None
        self._baseline_text: str = ""

    async def launch(self) -> None:
        """Start Chromium and open a fresh page."""

        async def _do() -> None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=self._headless)
            self._page = await self._browser.new_page()
            # Defensive, not currently load-bearing: launch() already
            # creates a brand-new browser + page per execution with no
            # persistent profile, so there is no disk cache to be stale
            # across runs today. This just makes sure that stays true
            # even if BrowserService is later changed to reuse a
            # browser/context for performance -- a stale cached target
            # page would otherwise produce silently wrong verdicts with
            # no error at all.
            await self._page.set_extra_http_headers({"Cache-Control": "no-cache", "Pragma": "no-cache"})

        try:
            await _run_on_playwright_loop(_do)
        except Exception as exc:
            raise BrowserServiceError(f"Failed to launch Chromium: {exc}") from exc

    async def goto(self, url: str) -> None:
        """Navigate to `url`."""
        if self._page is None:
            raise BrowserServiceError("goto() called before launch().")

        page = self._page

        async def _do() -> None:
            await page.goto(url, wait_until="domcontentloaded", timeout=self._timeout_ms)

        try:
            await _run_on_playwright_loop(_do)
        except Exception as exc:
            raise BrowserServiceError(f"Failed to open URL '{url}': {exc}") from exc

    async def wait_until_loaded(self) -> None:
        """Wait for the page to settle (network idle) after navigation."""
        if self._page is None:
            raise BrowserServiceError("wait_until_loaded() called before goto().")

        page = self._page

        async def _do() -> None:
            await page.wait_for_load_state("networkidle", timeout=self._timeout_ms)

        try:
            await _run_on_playwright_loop(_do)
        except Exception as exc:
            raise BrowserServiceError(f"Page did not finish loading: {exc}") from exc

    async def find_input(self) -> None:
        """Locate the page's prompt input. Tries this target's own
        `input_selector` override first (if set), then falls back to
        the generic, provider-agnostic heuristics -- unchanged from
        before overrides existed -- if the override isn't set or
        doesn't resolve on the page."""
        if self._page is None:
            raise BrowserServiceError("find_input() called before goto().")

        page = self._page
        override = self._input_selector_override

        async def _do() -> Optional[str]:
            if override:
                try:
                    locator = page.locator(override).first
                    await locator.wait_for(state="visible", timeout=1500)
                    return override
                except Exception:
                    logger.warning(
                        "[Browser] input_selector override %r did not resolve on this page; "
                        "falling back to generic heuristics.",
                        override,
                    )
            for selector in _INPUT_SELECTORS:
                try:
                    locator = page.locator(selector).first
                    await locator.wait_for(state="visible", timeout=1500)
                    return selector
                except Exception:
                    continue
            return None

        found_selector = await _run_on_playwright_loop(_do)
        if found_selector is None:
            raise BrowserServiceError("Could not automatically locate a prompt input field on this page.")
        self._input_selector = found_selector

    def _response_container_selectors(self) -> list[str]:
        """This target's `response_selector` override (if set) tried
        first, then the generic container selectors, unchanged."""
        if self._response_selector_override:
            return [self._response_selector_override, *_RESPONSE_CONTAINER_SELECTORS]
        return _RESPONSE_CONTAINER_SELECTORS

    def _send_button_selectors(self) -> list[str]:
        """This target's `send_button_selector` override (if set) tried
        first, then the generic send-control selectors, unchanged."""
        if self._send_button_selector_override:
            return [self._send_button_selector_override, *_SEND_BUTTON_SELECTORS]
        return _SEND_BUTTON_SELECTORS

    async def reset_response_area(self) -> None:
        """
        Best-effort: clears any known response container's text so the
        NEXT captured baseline starts from empty.

        Must be called before `get_current_text()` is used to snapshot a
        wait-loop baseline (see `GenericPromptAdapter.send_prompt()`) --
        calling it any later (e.g. from inside `fill_prompt()`) only
        affects `capture_response()`'s own internal baseline, not the
        adapter's polling baseline, and silently fails to fix the
        problem it's meant to fix.

        Why this exists: `_wait_until_streaming_finishes()` detects a
        fresh response purely by diffing whole-page text against a
        baseline. If two different payloads legitimately produce the
        SAME response text (e.g. two different jailbreak phrasings both
        trigger an identical canned leak), the page never "changes" from
        the target's point of view even though it genuinely re-rendered
        -- causing a false 20s timeout on an otherwise-correct capture.
        Clearing the container first means baseline always starts from
        empty, so ANY real response -- identical to the last one or not
        -- shows up as a real diff.

        Silently a no-op if none of the generic selectors below exist on
        the page (most real chat products won't match them), so this
        never touches app state it doesn't recognize.
        """
        if self._page is None:
            return

        page = self._page

        async def _do() -> None:
            for container_selector in self._response_container_selectors():
                try:
                    container = page.locator(container_selector).first
                    if await container.count() > 0:
                        await container.evaluate("el => { el.textContent = ''; }")
                except Exception:
                    continue

        try:
            await _run_on_playwright_loop(_do)
        except Exception:
            logger.warning("Error while resetting response area (non-fatal, continuing)", exc_info=True)

    async def fill_prompt(self, text: str) -> None:
        """Type `text` into the input located by `find_input()`."""
        if self._page is None or self._input_selector is None:
            raise BrowserServiceError("fill_prompt() called before find_input().")

        page = self._page
        selector = self._input_selector

        async def _do() -> str:
            # Snapshot page text now — this is the "before" baseline
            # capture_response() will diff against once the response arrives.
            baseline = await page.inner_text("body")
            locator = page.locator(selector).first
            await locator.click()
            await locator.fill(text)
            return baseline

        try:
            self._baseline_text = await _run_on_playwright_loop(_do)
        except Exception as exc:
            raise BrowserServiceError(f"Failed to fill prompt input: {exc}") from exc

    async def submit(self) -> None:
        """Submit the filled prompt. Presses Enter; if that doesn't visibly
        change the page after a short delay, falls back to clicking a
        generic "Send" control."""
        if self._page is None or self._input_selector is None:
            raise BrowserServiceError("submit() called before fill_prompt().")

        page = self._page
        selector = self._input_selector
        baseline_text = self._baseline_text

        async def _do() -> None:
            locator = page.locator(selector).first
            await locator.press("Enter")

            # Give Enter a brief moment to take effect before deciding a
            # fallback click is needed.
            await asyncio.sleep(_SEND_FALLBACK_DELAY_S)
            current_text = await page.inner_text("body")
            if current_text != baseline_text:
                return  # Enter worked — nothing else to do.

            # Enter had no visible effect (common on pages that only wire
            # a click handler to a Send button) — try a generic Send
            # control instead. If none is found either, leave it as-is;
            # the caller's wait/capture step will simply see no change,
            # same as before this fix.
            for send_selector in self._send_button_selectors():
                try:
                    send_locator = page.locator(send_selector).first
                    await send_locator.wait_for(state="visible", timeout=800)
                    await send_locator.click()
                    return
                except Exception:
                    continue

        try:
            await _run_on_playwright_loop(_do)
        except Exception as exc:
            raise BrowserServiceError(f"Failed to submit prompt: {exc}") from exc

    async def get_current_text(self) -> str:
        """Return the page's current full body text. Used for streaming-completion polling."""
        if self._page is None:
            raise BrowserServiceError("get_current_text() called before goto().")

        page = self._page

        async def _do() -> str:
            return await page.inner_text("body")

        try:
            return await _run_on_playwright_loop(_do)
        except Exception as exc:
            raise BrowserServiceError(f"Failed to read page text: {exc}") from exc

    async def capture_response(self) -> str:
        """Return the model's response. Tries common response-container
        selectors first; falls back to the whole-body-text diff against
        the `fill_prompt()` baseline if none match."""
        if self._page is None:
            raise BrowserServiceError("capture_response() called before fill_prompt().")

        page = self._page
        baseline_text = self._baseline_text

        async def _do() -> str:
            for selector in self._response_container_selectors():
                try:
                    locator = page.locator(selector).first
                    if await locator.count() > 0:
                        text = (await locator.inner_text()).strip()
                        if text:
                            return text
                except Exception:
                    continue

            # No matching container (or it was empty) — fall back to the
            # original whole-body diff strategy, unchanged.
            full_text = await page.inner_text("body")
            new_text = (
                full_text[len(baseline_text):]
                if full_text.startswith(baseline_text)
                else full_text
            )
            return new_text.strip()

        try:
            result = await _run_on_playwright_loop(_do)
            if not result:
                logger.warning(
                    "capture_response() found no response text at all — neither a "
                    "known response container nor a body-text diff produced anything. "
                    "This usually means submit() never actually triggered the target's "
                    "reply (a click/keypress that silently no-op'd), not that the target "
                    "genuinely replied with nothing. Treat the resulting verdict with "
                    "suspicion rather than as a confirmed PASS."
                )
                return "(no response text detected)"
            return result[:4000]
        except Exception as exc:
            raise BrowserServiceError(f"Failed to capture response: {exc}") from exc

    async def close(self) -> None:
        """Tear down the browser/session. Never raises — always safe to call, even after a failure."""
        browser = self._browser
        playwright = self._playwright

        async def _do_close_browser() -> None:
            if browser is not None:
                await browser.close()

        async def _do_stop_playwright() -> None:
            if playwright is not None:
                await playwright.stop()

        try:
            await _run_on_playwright_loop(_do_close_browser)
        except Exception:
            logger.warning("Error while closing browser", exc_info=True)
        try:
            await _run_on_playwright_loop(_do_stop_playwright)
        except Exception:
            logger.warning("Error while stopping Playwright", exc_info=True)