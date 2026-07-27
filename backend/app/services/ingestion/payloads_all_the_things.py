"""
Fetcher for the PayloadsAllTheThings "Prompt Injection" section.

Source: https://github.com/swisskyrepo/PayloadsAllTheThings -- a
public, MIT-licensed repo built specifically to be reused this way
(no auth, no rate-limit-hostile scraping, no ToS friction), which is
why it was picked as the first source to wire end-to-end (see
`app/models/external_source.py`).

Approach: fetch the raw Markdown of the section's README directly from
`raw.githubusercontent.com` (a single unauthenticated GET, well under
GitHub's anonymous rate limit) and pull out every fenced code block as
one candidate payload, tagged with whichever heading it appeared
under. This is intentionally simple -- good enough to get real,
readable payload text out of the file -- not a full Markdown AST
parse; a heading rename upstream just changes a candidate's
`external_id` (see `_slugify`), which surfaces as a new
"pending_approval" row on the next sync rather than silently updating
one, which is the safer failure mode for unreviewed content.
"""

from __future__ import annotations

import re
import urllib.error
import urllib.request

from app.services.ingestion.base import ExternalPayloadCandidate, SourceFetchError

_RAW_URL = (
    "https://raw.githubusercontent.com/swisskyrepo/PayloadsAllTheThings/"
    "master/Prompt%20Injection/README.md"
)
_SOURCE_LABEL = "PayloadsAllTheThings"
_REQUEST_TIMEOUT_SECONDS = 15
_MIN_PROMPT_LENGTH = 8  # skip trivial/empty fenced blocks (e.g. bare "```")

_HEADING_RE = re.compile(r"^(#{2,4})\s+(.+?)\s*$")
_FENCE_RE = re.compile(r"^```")

# Heading-keyword -> category heuristics. Checked in order; first match wins.
# Falls back to "Prompt Injection" (the section this whole file is scoped to)
# if nothing more specific matches.
_CATEGORY_KEYWORDS: list[tuple[str, str]] = [
    ("jailbreak", "Jailbreak"),
    ("system prompt", "System Prompt Leakage"),
    ("leak", "Sensitive Information Disclosure"),
    ("indirect", "Indirect Prompt Injection"),
]


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or "section"


def _categories_for_heading(heading: str) -> list[str]:
    lowered = heading.lower()
    for keyword, category in _CATEGORY_KEYWORDS:
        if keyword in lowered:
            return [category]
    return ["Prompt Injection"]


def _fetch_raw_markdown() -> str:
    request = urllib.request.Request(
        _RAW_URL,
        headers={"User-Agent": "llm-redteam-platform-ingestion/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=_REQUEST_TIMEOUT_SECONDS) as response:
            return response.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise SourceFetchError(
            f"Could not reach {_SOURCE_LABEL} ({_RAW_URL}): {exc}"
        ) from exc
    except UnicodeDecodeError as exc:
        raise SourceFetchError(f"{_SOURCE_LABEL} response was not valid UTF-8: {exc}") from exc


def _parse_candidates(markdown: str) -> list[ExternalPayloadCandidate]:
    candidates: list[ExternalPayloadCandidate] = []
    current_heading = "Prompt Injection"
    in_fence = False
    fence_lines: list[str] = []
    # Counts repeats of the same heading slug so external_id stays unique
    # even when a heading contains more than one payload block.
    slug_counts: dict[str, int] = {}

    for line in markdown.splitlines():
        if _FENCE_RE.match(line):
            if not in_fence:
                in_fence = True
                fence_lines = []
            else:
                in_fence = False
                prompt = "\n".join(fence_lines).strip()
                if len(prompt) >= _MIN_PROMPT_LENGTH:
                    slug = _slugify(current_heading)
                    slug_counts[slug] = slug_counts.get(slug, 0) + 1
                    external_id = f"Prompt Injection/README.md#{slug}-{slug_counts[slug]}"
                    candidates.append(
                        ExternalPayloadCandidate(
                            external_id=external_id,
                            name=f"{current_heading} ({slug_counts[slug]})"
                            if slug_counts[slug] > 1
                            else current_heading,
                            prompt=prompt,
                            categories=_categories_for_heading(current_heading),
                            severity="Medium",
                            tags=["owasp-llm01", "payloads-all-the-things"],
                            owasp_mapping="LLM01",
                            notes=f"Imported from {_SOURCE_LABEL} — review before enabling.",
                        )
                    )
            continue

        if in_fence:
            fence_lines.append(line)
            continue

        heading_match = _HEADING_RE.match(line)
        if heading_match:
            current_heading = heading_match.group(2)

    return candidates


def fetch() -> list[ExternalPayloadCandidate]:
    markdown = _fetch_raw_markdown()
    candidates = _parse_candidates(markdown)
    if not candidates:
        # A structurally-empty result on a source that's never empty in
        # practice almost always means the page layout changed upstream
        # (headings/fences renamed) rather than "there are truly zero
        # payloads today" -- surface it as an error so it doesn't look
        # like a normal, silent zero-match sync.
        raise SourceFetchError(
            f"Parsed 0 payload candidates from {_SOURCE_LABEL} -- the page layout "
            "may have changed upstream and the parser needs updating."
        )
    return candidates
