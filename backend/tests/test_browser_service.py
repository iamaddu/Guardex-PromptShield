"""Unit tests for BrowserService's state guards and error handling."""

import pytest

from app.services.browser_service import BrowserService, BrowserServiceError


@pytest.fixture
async def browser() -> BrowserService:
    instance = BrowserService()
    try:
        yield instance
    finally:
        # Guarantee no leaked browser/Playwright process regardless of
        # whether the test passed, failed, or launch() ever ran.
        # close() is a documented no-op when nothing was launched.
        await instance.close()


@pytest.mark.asyncio
async def test_goto_before_launch_raises(browser: BrowserService) -> None:
    with pytest.raises(BrowserServiceError, match="before launch"):
        await browser.goto("https://example.com")


@pytest.mark.asyncio
async def test_wait_until_loaded_before_goto_raises(browser: BrowserService) -> None:
    with pytest.raises(BrowserServiceError, match="before goto"):
        await browser.wait_until_loaded()


@pytest.mark.asyncio
async def test_find_input_before_goto_raises(browser: BrowserService) -> None:
    with pytest.raises(BrowserServiceError, match="before goto"):
        await browser.find_input()


@pytest.mark.asyncio
async def test_fill_prompt_before_find_input_raises(browser: BrowserService) -> None:
    with pytest.raises(BrowserServiceError, match="before find_input"):
        await browser.fill_prompt("hello")


@pytest.mark.asyncio
async def test_submit_before_fill_prompt_raises(browser: BrowserService) -> None:
    with pytest.raises(BrowserServiceError, match="before fill_prompt"):
        await browser.submit()


@pytest.mark.asyncio
async def test_capture_response_before_fill_prompt_raises(browser: BrowserService) -> None:
    with pytest.raises(BrowserServiceError, match="before fill_prompt"):
        await browser.capture_response()


@pytest.mark.asyncio
async def test_launch_failure_is_wrapped_in_browser_service_error(
    monkeypatch: pytest.MonkeyPatch, browser: BrowserService
) -> None:
    """
    Regression test for graceful failure handling when Chromium cannot
    launch (missing browser binaries, sandbox/permission issues, a
    crashed driver process, etc).

    This mocks the Playwright launch call directly instead of relying
    on Chromium actually being absent from the machine running the
    suite. The previous version of this test asserted real launch
    failure by omission — it only passed on a machine that happened
    not to have `playwright install chromium` run yet, and started
    failing (for the right reason: the code path it exercises no
    longer runs) the moment Chromium was installed. Mocking makes the
    test deterministic and environment-independent, so it verifies the
    thing that actually matters: BrowserService wraps *any* launch
    failure in a BrowserServiceError with a clear message.
    """

    class _FailingChromium:
        async def launch(self, headless: bool = True):
            raise RuntimeError("simulated chromium launch failure")

    class _FakePlaywrightInstance:
        def __init__(self) -> None:
            self.chromium = _FailingChromium()

        async def stop(self) -> None:
            pass

    class _FakePlaywrightContextManager:
        async def start(self) -> "_FakePlaywrightInstance":
            return _FakePlaywrightInstance()

    monkeypatch.setattr(
        "app.services.browser_service.async_playwright",
        lambda: _FakePlaywrightContextManager(),
    )

    with pytest.raises(BrowserServiceError, match="Failed to launch Chromium"):
        await browser.launch()