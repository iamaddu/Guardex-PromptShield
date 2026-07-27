"""
One-time data fix: backfill NULL `status`/`version` on existing
`payloads` rows.

Why this exists: the dev auto-migration in `app/db/base.py`
(`_add_missing_columns()`) only ever ADDS a missing column as
nullable -- by design, it never backfills a value into rows that
existed before the column did (see that function's own docstring).
When `status` (Payload's tri-state field) and `version` (payload
versioning, step 8) were added to the `Payload` model as required
(non-optional) fields, any payload row created before that stayed
NULL in the database, and `payload_service._to_domain()` would fail
Pydantic validation trying to load it -- see the `AttributeError`/
`ValidationError` this fixes.

`payload_service._to_domain()` was also given a defensive fallback
(`row.status or "active"`, `row.version or 1`) so reads no longer
crash even without running this -- but the underlying row is still
NULL until this runs once, which means an `UPDATE ... WHERE id = ...`
that doesn't touch status/version would keep writing NULL back. Run
this once, after pulling the latest code and restarting the backend
(so `init_db()` has already added the columns), to make the stored
data itself correct instead of relying on the read-time fallback.

Usage (from the `backend/` directory, with the venv active):
    python -m app.scripts.backfill_payload_defaults
"""

from __future__ import annotations

from sqlalchemy import text

from app.db.base import engine


def run() -> None:
    with engine.begin() as conn:
        status_result = conn.execute(
            text("UPDATE payloads SET status = 'active' WHERE status IS NULL")
        )
        version_result = conn.execute(
            text("UPDATE payloads SET version = 1 WHERE version IS NULL")
        )
    print(f"Backfilled status on {status_result.rowcount} payload(s).")
    print(f"Backfilled version on {version_result.rowcount} payload(s).")


if __name__ == "__main__":
    run()