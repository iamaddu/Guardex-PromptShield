"""
FastAPI dependencies for authentication and role-based access control.

`get_current_user` answers "who is this?" (reads the access-token
cookie, verifies it, loads the user). `require_role` answers "are they
allowed to do this?" -- it's a dependency *factory*: call it with the
roles allowed for a given route (e.g. `Depends(require_role("Admin"))`)
and it returns a dependency that enforces exactly that.

Both raise `HTTPException` directly rather than returning `None`/`False`
-- there's no legitimate "logged in as nobody" state past this layer,
so every route that depends on either is guaranteed either a valid
`User` or a 401/403 before its own body ever runs.

Test suites that don't want to exercise real login flows override
`get_current_user` via `app.dependency_overrides` (see `tests/conftest.py`)
-- because `require_role` itself depends on `get_current_user` via
`Depends(...)`, overriding just that one callable is enough to bypass
auth everywhere it's used, without needing to touch every route or
every test file individually.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status

from app.models.user import User, UserRole
from app.services import auth_service
from app.services.auth_service import InvalidTokenError, UserNotFoundError

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated.",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(request: Request) -> User:
    """
    Reads the `access_token` httpOnly cookie set by
    `POST /api/v1/auth/login`, verifies it, and loads the current
    user. Raises 401 if the cookie is missing, the token is invalid or
    expired, the user no longer exists, or the account is inactive.
    """
    token = request.cookies.get("access_token")
    if not token:
        raise _UNAUTHORIZED

    try:
        payload = auth_service.decode_token(token, expected_type="access")
    except InvalidTokenError:
        raise _UNAUTHORIZED from None

    user_id = payload.get("sub")
    if not user_id:
        raise _UNAUTHORIZED

    try:
        user = auth_service.get_user(user_id)
    except UserNotFoundError:
        raise _UNAUTHORIZED from None

    if not user.is_active:
        raise _UNAUTHORIZED

    return user


def require_role(*allowed_roles: UserRole):
    """
    Dependency factory. Usage on a route:

        @router.post(..., dependencies=[Depends(require_role("Admin"))])

    or, if the route body also needs the user:

        def create_target(..., user: User = Depends(require_role("Admin"))):

    Raises 403 (not 404) when the role doesn't match -- the resource
    exists and the caller is known, they're just not permitted, which
    is the correct semantic for an authenticated-but-forbidden request.
    """

    def _check_role(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"This action requires one of the following roles: "
                    f"{', '.join(allowed_roles)}."
                ),
            )
        return current_user

    return _check_role
