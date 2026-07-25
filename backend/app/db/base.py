"""
Database engine and session setup.

Uses SQLite by default (see `DATABASE_URL` in `app/core/config.py`) --
a single `promptshield.db` file created automatically next to the
backend, with zero external setup. Every service in `app/services/`
talks to the database exclusively through SQLAlchemy's `Session`, so
switching to PostgreSQL later is a one-line env var change, not a
code change:

    DATABASE_URL=postgresql+psycopg2://user:password@host:5432/promptshield

`pool_pre_ping=True` is enabled unconditionally -- it's a no-op cost
for SQLite but protects PostgreSQL connections from going stale behind
a load balancer/proxy or after a period of idleness, which is exactly
the kind of failure that only shows up in a real deployment, not local
dev. It is not SQLite-specific, so it stays on regardless of backend.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# `check_same_thread=False` is a SQLite-specific requirement: FastAPI
# can call a route (and therefore open a session) from a different
# thread than the one that created the engine. This is safe here
# because every service opens and closes its own short-lived session
# per call rather than sharing one across threads or requests. It is
# omitted for every other backend (e.g. PostgreSQL), where it doesn't
# apply and isn't a valid connect arg.
_is_sqlite = settings.DATABASE_URL.startswith("sqlite")
_connect_args = {"check_same_thread": False} if _is_sqlite else {}

engine = create_engine(settings.DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Shared declarative base for every ORM model in `app/db/models.py`."""


def init_db() -> None:
    """
    Create every table that doesn't exist yet. Called once at app
    startup (see `app/main.py`).

    Uses `Base.metadata.create_all` rather than Alembic migrations --
    the right tradeoff for this project's current scope. Reach for
    real migrations later if the schema needs to evolve after data
    already exists in a deployed environment (especially once
    PostgreSQL is in use).
    """
    from app.db import models  # noqa: F401 - import registers models on Base.metadata

    Base.metadata.create_all(bind=engine)


def get_session() -> Session:
    """Return a new session. Caller is responsible for closing it -- use `with get_session() as session:`."""
    return SessionLocal()


# Run once, the moment this module is first imported (by any service).
# This is required, not just a convenience: `payload_service.py` seeds
# starter payloads as a module-level side effect at import time (so the
# Payload Library is never empty on a fresh start), which means the
# tables must already exist before that import finishes. Calling
# `init_db()` again later from `main.py` on app startup is harmless --
# `create_all` only creates tables that don't already exist.
init_db()
