"""
Shared FastAPI dependencies.

`get_current_user` is the single dependency every protected router
uses -- wired in once at the router level in `app/api/routes/api_v1.py`
rather than repeated per-route -- to require and resolve a valid JWT
bearer token into the calling `User`.
"""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError

from app.core.security import decode_access_token
from app.models.user import User
from app.services import user_service
from app.services.user_service import UserNotFoundError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_error
    try:
        user_id = decode_access_token(token)
    except JWTError as exc:
        raise credentials_error from exc

    try:
        return user_service.get_user(user_id)
    except UserNotFoundError as exc:
        raise credentials_error from exc