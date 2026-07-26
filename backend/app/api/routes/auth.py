"""
Authentication endpoints.

Tokens are issued as httpOnly, Secure, SameSite cookies -- never
returned in the JSON body -- so the frontend never touches the raw
JWT string (see `app/core/config.py::COOKIE_SECURE` /
`COOKIE_SAMESITE` and the module docstring in
`app/services/auth_service.py`).

Unlike every other router in `app/api/routes/`, these routes are
intentionally NOT behind `Depends(require_role(...))` -- `/login` has
to be reachable while logged out, and `/refresh` authenticates via the
refresh cookie itself rather than the access-token dependency. `/me`
and `/change-password` use `Depends(get_current_user)` directly since
any authenticated user (any role) may call them for their own account.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, UserRead
from app.services import auth_service
from app.services.auth_service import InvalidCredentialsError, InvalidTokenError, UserNotFoundError

logger = get_logger(__name__)
settings = get_settings()

router = APIRouter(prefix="/auth", tags=["Auth"])

_ACCESS_COOKIE = "access_token"
_REFRESH_COOKIE = "refresh_token"

_INVALID_REFRESH = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Refresh token is missing, invalid, or expired. Please log in again.",
)


def _set_auth_cookies(response: Response, user: User) -> None:
    access_token = auth_service.create_access_token(user)
    refresh_token = auth_service.create_refresh_token(user)

    common_kwargs = dict(
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )
    response.set_cookie(
        _ACCESS_COOKIE,
        access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        **common_kwargs,
    )
    response.set_cookie(
        _REFRESH_COOKIE,
        refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        **common_kwargs,
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(_ACCESS_COOKIE, path="/")
    response.delete_cookie(_REFRESH_COOKIE, path="/")


@router.post(
    "/login",
    response_model=UserRead,
    summary="Log in",
    description="Verifies email/password and sets httpOnly access + refresh token cookies.",
)
def login(payload: LoginRequest, response: Response) -> UserRead:
    try:
        user = auth_service.authenticate_user(payload.email, payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    _set_auth_cookies(response, user)
    logger.info("User logged in: %s (%s)", user.id, user.role)
    return user


@router.post(
    "/refresh",
    response_model=UserRead,
    summary="Refresh the access token",
    description=(
        "Uses the refresh_token cookie (NOT the access_token cookie) to issue a fresh "
        "access + refresh token pair. Call this when a request comes back 401 due to "
        "access-token expiry."
    ),
)
def refresh(request: Request, response: Response) -> UserRead:
    token = request.cookies.get(_REFRESH_COOKIE)
    if not token:
        raise _INVALID_REFRESH

    try:
        payload = auth_service.decode_token(token, expected_type="refresh")
    except InvalidTokenError:
        raise _INVALID_REFRESH from None

    try:
        user = auth_service.get_user(payload.get("sub", ""))
    except UserNotFoundError:
        raise _INVALID_REFRESH from None

    if not user.is_active:
        raise _INVALID_REFRESH

    # Rotate both tokens on every refresh (not just the access token) --
    # keeps a leaked refresh token's usable window as short as possible.
    _set_auth_cookies(response, user)
    return user


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Log out",
    description="Clears the access and refresh token cookies. Does not require a valid session.",
)
def logout(response: Response) -> None:
    _clear_auth_cookies(response)


@router.get(
    "/me",
    response_model=UserRead,
    summary="Get the current authenticated user",
)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserRead:
    return current_user


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Change the current user's own password",
)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
) -> None:
    try:
        auth_service.change_password(current_user.id, payload.current_password, payload.new_password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    logger.info("Password changed: %s", current_user.id)
