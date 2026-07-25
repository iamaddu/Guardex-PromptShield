"""
Authentication endpoints: register, login, current-user lookup.

Unlike every other router in `app/api/routes/`, this one is mounted
without the `get_current_user` dependency (see `api_v1.py`) -- you
can't require a token to obtain a token. `GET /auth/me` is the one
route here that does need it, so it takes the dependency directly.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.core.logging import get_logger
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserRead
from app.services import user_service
from app.services.user_service import InvalidCredentialsError, UserAlreadyExistsError

logger = get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
def register(payload: RegisterRequest) -> TokenResponse:
    try:
        user = user_service.register_user(payload)
    except UserAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    token = create_access_token(subject=user.id)
    logger.info("User registered: %s", user.id)
    return TokenResponse(access_token=token, user=UserRead(**user.model_dump()))


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with email and password",
)
def login(payload: LoginRequest) -> TokenResponse:
    try:
        user = user_service.authenticate_user(payload.email, payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    token = create_access_token(subject=user.id)
    logger.info("User logged in: %s", user.id)
    return TokenResponse(access_token=token, user=UserRead(**user.model_dump()))


@router.get(
    "/me",
    response_model=UserRead,
    summary="Get the currently authenticated user",
)
def read_me(current_user: User = Depends(get_current_user)) -> UserRead:
    return UserRead(**current_user.model_dump())