"""
Payload Update Service (project step 7).

Turns an external source's raw candidates into new Payload Library
rows, landing every genuinely-new one as `pending_approval` for an
Admin to review (see `POST /payloads/{id}/approve` and
`.../reject` in `app/api/routes/payloads.py`). This module owns the
one piece of policy the fetchers themselves don't know about: how to
decide "is this candidate already in the library?"

Dedup strategy (source, external_id) first, fuzzy text second:
  1. Exact: does a payload already exist with the same `source` and
     `external_id`? This is the expected hit on every re-sync after
     the first one — cheap, unambiguous, and correct even if the
     matched payload's prompt text was edited locally afterward.
  2. Fuzzy fallback: only reached when (1) misses (i.e. this exact
     external_id has never been seen). Normalizes both the candidate's
     and each existing payload's prompt text (lowercase, whitespace
     collapsed) and compares with `difflib.SequenceMatcher`. A ratio
     at/above `_FUZZY_MATCH_THRESHOLD` is treated as "already have
     this" and skipped rather than re-added -- this is what catches
     the same payload text reachable under two different external_ids
     (e.g. it moved to a different heading/file upstream) or content
     that was already added manually before ingestion existed.

Runs are on-demand only (an Admin clicking "Sync now") -- there is
deliberately no scheduler/background task here.
"""

from __future__ import annotations

import difflib
import re
from datetime import datetime, timezone

from app.db.base import get_session
from app.db.models import IngestionRunORM
from app.models.external_source import EXTERNAL_SOURCE_DEFINITIONS, get_definition
from app.models.ingestion_run import IngestionRun
from app.models.payload import Payload
from app.services import payload_service
from app.services.ingestion.base import ExternalPayloadCandidate, SourceFetchError
from app.services.ingestion.registry import get_fetcher

_FUZZY_MATCH_THRESHOLD = 0.92


class UnknownSourceError(Exception):
    def __init__(self, source: str):
        self.source = source
        super().__init__(f"Unknown external source: '{source}'.")


class SourceNotImplementedError(Exception):
    def __init__(self, source: str, label: str):
        self.source = source
        self.label = label
        super().__init__(
            f"'{label}' doesn't have a fetcher wired up yet. "
            "Currently only PayloadsAllTheThings is implemented — see "
            "app/services/ingestion/registry.py."
        )


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _to_domain(row: IngestionRunORM) -> IngestionRun:
    return IngestionRun(
        id=row.id,
        source=row.source,
        triggered_by=row.triggered_by,
        status=row.status,
        fetched_count=row.fetched_count,
        created_count=row.created_count,
        duplicate_count=row.duplicate_count,
        error_message=row.error_message,
        started_at=row.started_at,
        finished_at=row.finished_at,
    )


def list_runs(source: str | None = None, limit: int = 50) -> list[IngestionRun]:
    with get_session() as session:
        query = session.query(IngestionRunORM)
        if source is not None:
            query = query.filter(IngestionRunORM.source == source)
        rows = query.order_by(IngestionRunORM.started_at.desc()).limit(limit).all()
        return [_to_domain(row) for row in rows]


def _latest_run_by_source() -> dict[str, IngestionRun]:
    """Most recent run per source, for the sources list's 'last synced' display."""
    latest: dict[str, IngestionRun] = {}
    for run in list_runs(limit=500):
        if run.source not in latest:
            latest[run.source] = run
    return latest


def list_sources() -> list[dict]:
    """Source metadata for the Admin ingestion screen, each with its most recent run (if any)."""
    latest_runs = _latest_run_by_source()
    results: list[dict] = []
    for definition in EXTERNAL_SOURCE_DEFINITIONS:
        last_run = latest_runs.get(definition.key)
        results.append(
            {
                "key": definition.key,
                "label": definition.label,
                "description": definition.description,
                "homepage_url": definition.homepage_url,
                "implemented": definition.implemented,
                "last_run": last_run,
            }
        )
    return results


def _find_fuzzy_duplicate(candidate_prompt: str, existing_normalized_prompts: list[str]) -> bool:
    normalized_candidate = _normalize(candidate_prompt)
    for existing in existing_normalized_prompts:
        if difflib.SequenceMatcher(None, normalized_candidate, existing).ratio() >= _FUZZY_MATCH_THRESHOLD:
            return True
    return False


def _candidate_to_payload(candidate: ExternalPayloadCandidate, source_label: str) -> Payload:
    return Payload(
        name=candidate.name,
        categories=candidate.categories,
        description=None,
        prompt=candidate.prompt,
        severity=candidate.severity,
        tags=candidate.tags,
        status="pending_approval",
        risk_score=None,
        owasp_mapping=candidate.owasp_mapping,
        source=source_label,
        external_id=candidate.external_id,
        author=None,
        version=1,
        notes=candidate.notes,
    )


def sync_source(source: str, triggered_by: str | None = None) -> IngestionRun:
    """
    Runs one on-demand sync against `source` and returns the resulting
    `IngestionRun` record (also persisted, for history). Every new,
    non-duplicate candidate is created as a `pending_approval` payload;
    nothing existing is ever modified or deleted by a sync.

    Raises `UnknownSourceError` for a source key that isn't in
    `EXTERNAL_SOURCE_DEFINITIONS` at all, and `SourceNotImplementedError`
    for one that's defined but has no fetcher registered yet. Both are
    raised BEFORE any `IngestionRunORM` row is written, since there is
    nothing to log a history entry for in either case.
    """
    definition = get_definition(source)
    if definition is None:
        raise UnknownSourceError(source)

    fetcher = get_fetcher(source)
    if fetcher is None:
        raise SourceNotImplementedError(source, definition.label)

    source_label = definition.label

    with get_session() as session:
        run_row = IngestionRunORM(source=source, triggered_by=triggered_by, status="running")
        session.add(run_row)
        session.commit()
        session.refresh(run_row)
        run_id = run_row.id

    try:
        candidates = fetcher()
    except SourceFetchError as exc:
        with get_session() as session:
            run_row = session.get(IngestionRunORM, run_id)
            run_row.status = "failed"
            run_row.error_message = str(exc)
            run_row.finished_at = datetime.now(timezone.utc)
            session.commit()
            session.refresh(run_row)
            return _to_domain(run_row)

    existing_payloads = payload_service.list_payloads()
    existing_normalized_prompts = [_normalize(p.prompt) for p in existing_payloads]

    created_count = 0
    duplicate_count = 0

    for candidate in candidates:
        existing = payload_service.find_by_external_id(source_label, candidate.external_id)
        if existing is not None:
            duplicate_count += 1
            continue

        if _find_fuzzy_duplicate(candidate.prompt, existing_normalized_prompts):
            duplicate_count += 1
            continue

        new_payload = payload_service.create_ingested_payload(
            _candidate_to_payload(candidate, source_label)
        )
        existing_normalized_prompts.append(_normalize(new_payload.prompt))
        created_count += 1

    with get_session() as session:
        run_row = session.get(IngestionRunORM, run_id)
        run_row.status = "success"
        run_row.fetched_count = len(candidates)
        run_row.created_count = created_count
        run_row.duplicate_count = duplicate_count
        run_row.finished_at = datetime.now(timezone.utc)
        session.commit()
        session.refresh(run_row)
        return _to_domain(run_row)
