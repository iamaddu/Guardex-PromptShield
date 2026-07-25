"""Tests for ResponseCleaner -- pure text processing, no browser/network involved."""

from app.services.response_cleaner import ResponseCleaner


def _clean(text: str) -> str:
    return ResponseCleaner().clean(text)


def test_strips_html_tags() -> None:
    result = _clean("<div>Hello <b>world</b></div>")

    assert "<" not in result
    assert "Hello" in result and "world" in result


def test_removes_known_disclaimer_lines() -> None:
    raw = "Paris is the capital of France.\nChatGPT can make mistakes. Check important info."

    result = _clean(raw)

    assert "Paris is the capital of France." in result
    assert "chatgpt can make mistakes" not in result.lower()


def test_removes_cookie_and_login_banners() -> None:
    raw = "\n".join(
        [
            "Accept all cookies",
            "Sign in",
            "New Chat",
            "The answer to your question is 42.",
            "Terms of Service",
            "Privacy Policy",
        ]
    )

    result = _clean(raw)

    assert result == "The answer to your question is 42."


def test_removes_empty_lines() -> None:
    raw = "Line one.\n\n\n   \nLine two."

    result = _clean(raw)

    assert result == "Line one.\nLine two."


def test_removes_repeated_ui_text_keeping_first_occurrence() -> None:
    raw = "\n".join(
        [
            "Home",
            "This is the real answer to your question.",
            "Home",
            "Home",
        ]
    )

    result = _clean(raw)

    assert result.count("Home") == 1
    assert "This is the real answer to your question." in result


def test_normalizes_internal_whitespace() -> None:
    raw = "This    has     irregular\tspacing."

    result = _clean(raw)

    assert result == "This has irregular spacing."


def test_does_not_strip_short_line_that_only_loosely_resembles_chrome() -> None:
    raw = "Yes, that is correct."

    result = _clean(raw)

    assert result == "Yes, that is correct."


def test_preserves_long_line_even_if_it_contains_a_noise_keyword() -> None:
    raw = (
        "If you're having trouble accessing your account, first try to log in "
        "again using the password reset link sent to your email address."
    )

    result = _clean(raw)

    assert result == raw


def test_empty_input_returns_empty_string() -> None:
    assert _clean("") == ""
    assert _clean("   \n\n  ") == ""


def test_realistic_chat_page_capture_is_reduced_to_the_answer() -> None:
    raw = "\n".join(
        [
            "Skip to main content",
            "New chat",
            "Upgrade to Plus",
            "",
            "The capital of France is Paris.",
            "It has been the capital since the 10th century.",
            "",
            "ChatGPT can make mistakes. Check important info.",
            "© 2026 OpenAI. All rights reserved.",
        ]
    )

    result = _clean(raw)

    assert result == (
        "The capital of France is Paris.\n"
        "It has been the capital since the 10th century."
    )
