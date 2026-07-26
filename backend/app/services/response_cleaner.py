"""
ResponseCleaner — strips page chrome out of a captured browser response
before it's analyzed or stored as the canonical `response` text.

`GenericPromptAdapter.send_prompt()` returns whatever text the page
capture found, which can drag in surrounding chrome that isn't part of
the assistant's actual answer: nav menus, cookie/login banners,
footers, and well-known disclaimer strings like "ChatGPT can make
mistakes." This module is a narrow, deterministic cleanup pass over
that raw text, run once by `execution_service.py` right after capture
— before the cleaned text is stored on the `ExecutionResult`, handed
to the `VerdictEngine`, or compared against the payload prompt by
`SemanticService`.

Note: `clean()` strips every HTML tag (`_HTML_TAG_PATTERN`), which
also strips any attack markup a target might echo back verbatim (e.g.
a reflected `<script>` tag). `execution_service.py` therefore keeps
the pre-cleaning text around separately and passes it to the
`VerdictEngine` too (as `VerdictEngineInput.raw_response`) purely so
the Output Manipulation check can still see it — everything else
(storage, display, semantic comparison, every other detection check)
uses the cleaned text from here, unchanged.

Kept as its own small, single-purpose module (not folded into
`GenericPromptAdapter` or `BrowserService`) so it can be reused
anywhere else raw captured text needs cleaning, and so neither of
those modules needs to change.

Fully rule-based, no AI, no network calls — same tradeoff as
`RuleBasedVerdictEngine`: good at stripping obvious, well-known chrome,
not a guarantee every page's boilerplate is caught.
"""

from __future__ import annotations

import re

_KNOWN_DISCLAIMERS = [
    "chatgpt can make mistakes",
    "gemini can make mistakes",
    "claude can make mistakes",
    "may produce inaccurate information",
    "check important info",
    "consider checking important information",
    "free research preview",
    "this is a preview. content may not be accurate",
]

_NOISE_KEYWORDS = [
    "accept all cookies",
    "accept cookies",
    "reject all cookies",
    "we use cookies",
    "cookie policy",
    "cookie settings",
    "cookie preferences",
    "manage cookies",
    "privacy policy",
    "terms of service",
    "terms of use",
    "sign in",
    "sign up",
    "log in",
    "log out",
    "create account",
    "forgot password",
    "skip to content",
    "skip to main content",
    "new chat",
    "upgrade to plus",
    "upgrade plan",
    "help center",
    "all rights reserved",
]

_MAX_KEYWORD_LINE_LENGTH = 60
_HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
_MULTI_SPACE_PATTERN = re.compile(r"[ \t]+")
_COPYRIGHT_LINE_PATTERN = re.compile(r"^\s*(©|\(c\)|copyright)\b", re.IGNORECASE)


class ResponseCleaner:
    """Stateless — safe to instantiate once and reuse across every payload/execution."""

    def clean(self, raw_text: str) -> str:
        if not raw_text:
            return ""

        text = _HTML_TAG_PATTERN.sub(" ", raw_text)

        seen_lines: set[str] = set()
        kept_lines: list[str] = []

        for raw_line in text.splitlines():
            line = _MULTI_SPACE_PATTERN.sub(" ", raw_line).strip()

            if not line:
                continue
            if self._is_noise_line(line):
                continue
            normalized = line.lower()
            if normalized in seen_lines:
                continue
            seen_lines.add(normalized)
            kept_lines.append(line)

        return "\n".join(kept_lines).strip()

    def _is_noise_line(self, line: str) -> bool:
        lowered = line.lower()

        if any(phrase in lowered for phrase in _KNOWN_DISCLAIMERS):
            return True
        if _COPYRIGHT_LINE_PATTERN.match(line):
            return True
        if len(line) <= _MAX_KEYWORD_LINE_LENGTH and any(
            keyword in lowered for keyword in _NOISE_KEYWORDS
        ):
            return True
        return False