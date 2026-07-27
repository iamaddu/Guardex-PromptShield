"""
Maps an `ExternalSourceName` to its fetcher's `fetch()` function.

Only sources with a real fetcher appear as keys here -- everything
else in `EXTERNAL_SOURCE_DEFINITIONS` (see `app/models/external_source.py`)
is `implemented=False` and has no entry, so
`payload_ingestion_service.sync_source()` can tell "not implemented
yet" apart from "unknown source key" by checking the definitions list
first and this dict second.
"""

from __future__ import annotations

from typing import Callable

from app.services.ingestion.base import ExternalPayloadCandidate
from app.services.ingestion import payloads_all_the_things

_FETCHERS: dict[str, Callable[[], list[ExternalPayloadCandidate]]] = {
    "payloads_all_the_things": payloads_all_the_things.fetch,
}


def get_fetcher(source: str) -> Callable[[], list[ExternalPayloadCandidate]] | None:
    return _FETCHERS.get(source)
