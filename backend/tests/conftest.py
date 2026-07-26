"""
Shared test fixtures.

Two responsibilities:

1. Sets required env vars (JWT_SECRET_KEY, an isolated DATABASE_URL,
   etc.) BEFORE any app module is imported by a test file. This has to
   happen at module import time, not inside a fixture -- pytest always
   imports `conftest.py` before collecting/importing test modules in
   the same directory, so this runs first as long as it stays at
   module level here.

2. Provides an autouse fixture that overrides `get_current_user` with
   a fixed mock Admin for every existing test file (test_targets.py,
   test_reports.py, ...) -- all of it was written and passing before
   RBAC existed, and exercises business logic, not auth, so none of it
   should need to change. Only `tests/test_auth.py`, marked with
   `@pytest.mark.real_auth`, exercises the real login/JWT/cookie/role
   flow end-to-end.
"""

from __future__ import annotations

import os

os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-do-not-use-in-production")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_promptshield.db")
os.environ.setdefault("BACKEND_CORS_ORIGINS", "http://localhost:5173")
# TestClient talks to the app over plain http://testserver, not https.
# COOKIE_SECURE defaults to True in app.core.config.Settings, which is
# correct for real deployments -- but it means a Secure cookie set by
# /auth/login gets silently dropped by httpx's cookie jar on every
# subsequent request in the same test, since Secure cookies are never
# stored/sent over an insecure connection. Relax it here the same way
# the config docstring says to for plain-HTTP local dev.
os.environ.setdefault("COOKIE_SECURE", "false")
# Bootstrap is opt-in per-env; leave unset in tests so test_auth.py has
# full control over which users exist via app.dependency_overrides / auth_service directly.
os.environ.setdefault("INITIAL_ADMIN_EMAIL", "")
os.environ.setdefault("INITIAL_ADMIN_PASSWORD", "")

import pytest  # noqa: E402

from app.api import deps  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User  # noqa: E402

MOCK_ADMIN_ID = "00000000-0000-0000-0000-000000000001"


def _mock_admin_user() -> User:
    return User(
        id=MOCK_ADMIN_ID,
        email="mock-admin@promptshield.test",
        role="Admin",
        is_active=True,
    )


@pytest.fixture(autouse=True)
def _bypass_auth_by_default(request: pytest.FixtureRequest):
    """
    Overrides `get_current_user` with a fixed mock Admin for every test
    EXCEPT ones marked `@pytest.mark.real_auth`. Because `require_role(...)`
    (see `app/api/deps.py`) itself depends on `get_current_user` via
    `Depends(...)`, overriding this one callable is enough to bypass
    every role check everywhere it's used -- no other test file needs
    to know RBAC exists.
    """
    if "real_auth" in request.keywords:
        yield
        return

    app.dependency_overrides[deps.get_current_user] = _mock_admin_user
    yield
    app.dependency_overrides.pop(deps.get_current_user, None)
