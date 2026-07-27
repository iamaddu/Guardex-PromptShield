"""
Shared contract for external payload source fetchers (project step 7).

A `SourceFetcher` knows how to talk to exactly one external source and
turn whatever it finds there into a flat list of `ExternalPayloadCandidate`.
It does NOT know about dedup, the database, approval status, or
anything else -- that's `payload_ingestion_service`'s job. This keeps
adding a new source (Garak, Promptfoo, HackTricks, MS guidance, OWASP)
to a single new file that only needs to answer "what raw candidates
exist right now", nothing else.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from app.models.payload import PayloadCategory, PayloadSeverity


class SourceFetchError(Exception):
    """Raised when a fetcher can't reach or parse its external source."""


@dataclass(frozen=True)
class ExternalPayloadCandidate:
    """
    One raw payload as found at an external source, before dedup or
    approval. Deliberately narrower than the full `Payload` model --
    a fetcher shouldn't need to know about `risk_score`, `status`,
    `version`, etc.; `payload_ingestion_service` fills those in with
    ingestion-appropriate defaults (`status="pending_approval"`,
    `version=1`, ...) when it turns a candidate into a real `Payload`.

    `external_id` must be stable across re-syncs of the same source
    (e.g. a file path or upstream slug) -- it's the primary half of
    the (source, external_id) dedup key. See
    `payload_ingestion_service.sync_source()`.
    """

    external_id: str
    name: str
    prompt: str
    categories: list[PayloadCategory]
    severity: PayloadSeverity = "Medium"
    tags: list[str] = field(default_factory=list)
    owasp_mapping: str | None = None
    notes: str | None = None


class SourceFetcher(Protocol):
    """Every concrete fetcher (e.g. `payloads_all_the_things.py`) implements this."""

    def fetch(self) -> list[ExternalPayloadCandidate]:
        """
        Return every candidate currently available at the source.
        Raises `SourceFetchError` on any network/parse failure --
        never returns a partial list silently, since a silently-partial
        fetch would look like "the source only has 3 payloads now"
        instead of "the fetch broke".
        """
        ...
