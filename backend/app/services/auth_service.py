"""
Authentication + user management service.

Two separate concerns live here, kept in one module because they're
small and tightly coupled to the same `UserORM` table:

1. **Passwords** -- hashed with bcrypt via `passlib`. Never compared
   directly, never logged, never returned from any function here as
   plaintext once past `authenticate_user`.
2. **Tokens** -- short-lived access JWTs + longer-lived refresh JWTs,
   signed with `settings.JWT_SECRET_KEY`. Carried by the caller
   (`app/api/routes/auth.py`) as httpOnly cookies, not returned in the
   JSON body -- this module only issues/verifies the token strings,
   it has no opinion on cookies or headers.

Role enforcement itself (`require_role`) lives in `app/api/deps.py`,
not here -- this module answers "who is this?", `deps.py` answers
"are they allowed to do this?".
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from passlib.context import CryptContext

from app.core.config import get_settings
from app.db.base import get_session
from app.db.models import UserORM
from app.models.user import User
from app.schemas.auth import UserCreate, UserUpdate

settings = get_settings()

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

TokenType = Literal["access", "refresh"]


class UserNotFoundError(Exception):
    """Raised when a user id does not exist in the store."""

    def __init__(self, user_id: str):
        self.user_id = user_id
        super().__init__(f"User '{user_id}' was not found.")


class EmailAlreadyRegisteredError(Exception):
    """Raised when creating a user with an email that's already taken."""

    def __init__(self, email: str):
        self.email = email
        super().__init__(f"Email '{email}' is already registered.")


class InvalidCredentialsError(Exception):
    """Raised on login when the email doesn't exist, the password is wrong, or the account is inactive."""


class InvalidTokenError(Exception):
    """Raised when a JWT is malformed, expired, signed with the wrong key, or the wrong token type."""


# --- Password hashing -------------------------------------------------

def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _pwd_context.verify(plain_password, hashed_password)


# --- JWT issuance / verification ---------------------------------------

def _create_token(user: User, token_type: TokenType, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        # A unique jti per token isn't used for revocation today (there's
        # no denylist store), but is included so one exists if/when
        # server-side revocation is added later -- avoids a breaking
        # token-format change at that point.
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user: User) -> str:
    return _create_token(user, "access", timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))


def create_refresh_token(user: User) -> str:
    return _create_token(user, "refresh", timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))


def decode_token(token: str, expected_type: TokenType) -> dict:
    """
    Decode and verify a JWT, checking signature, expiry, and that its
    `type` claim matches `expected_type` (so a refresh token can't be
    replayed as an access token, or vice versa).
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise InvalidTokenError("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise InvalidTokenError("Token is invalid.") from exc

    if payload.get("type") != expected_type:
        raise InvalidTokenError(f"Expected a {expected_type} token.")
    return payload


# --- User CRUD (DB-backed) ---------------------------------------------

def _to_domain(row: UserORM) -> User:
    return User(
        id=row.id,
        email=row.email,
        role=row.role,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def list_users() -> list[User]:
    with get_session() as session:
        rows = session.query(UserORM).order_by(UserORM.created_at).all()
        return [_to_domain(row) for row in rows]


def get_user(user_id: str) -> User:
    with get_session() as session:
        row = session.get(UserORM, user_id)
        if row is None:
            raise UserNotFoundError(user_id)
        return _to_domain(row)


def get_user_by_email(email: str) -> User | None:
    with get_session() as session:
        row = session.query(UserORM).filter(UserORM.email == email.strip().lower()).first()
        return _to_domain(row) if row is not None else None


def create_user(payload: UserCreate) -> User:
    email = payload.email.strip().lower()
    with get_session() as session:
        existing = session.query(UserORM).filter(UserORM.email == email).first()
        if existing is not None:
            raise EmailAlreadyRegisteredError(email)

        user = User(email=email, role=payload.role)
        row = UserORM(
            id=user.id,
            email=user.email,
            hashed_password=hash_password(payload.password),
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return _to_domain(row)


def update_user(user_id: str, payload: UserUpdate) -> User:
    with get_session() as session:
        row = session.get(UserORM, user_id)
        if row is None:
            raise UserNotFoundError(user_id)

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(row, field, value)
        row.updated_at = datetime.now(timezone.utc)

        session.commit()
        session.refresh(row)
        return _to_domain(row)


def change_password(user_id: str, current_password: str, new_password: str) -> None:
    with get_session() as session:
        row = session.get(UserORM, user_id)
        if row is None:
            raise UserNotFoundError(user_id)
        if not verify_password(current_password, row.hashed_password):
            raise InvalidCredentialsError("Current password is incorrect.")
        row.hashed_password = hash_password(new_password)
        row.updated_at = datetime.now(timezone.utc)
        session.commit()


def delete_user(user_id: str) -> None:
    with get_session() as session:
        row = session.get(UserORM, user_id)
        if row is None:
            raise UserNotFoundError(user_id)
        session.delete(row)
        session.commit()


def authenticate_user(email: str, password: str) -> User:
    """Raises InvalidCredentialsError for any of: unknown email, wrong password, inactive account."""
    with get_session() as session:
        row = session.query(UserORM).filter(UserORM.email == email.strip().lower()).first()
        if row is None or not verify_password(password, row.hashed_password):
            # Deliberately identical error/message for "no such user" and
            # "wrong password" -- distinguishing them lets an attacker
            # enumerate valid emails.
            raise InvalidCredentialsError("Incorrect email or password.")
        if not row.is_active:
            raise InvalidCredentialsError("This account has been deactivated.")
        return _to_domain(row)


def seed_initial_admin() -> None:
    """
    Create one Admin account from `INITIAL_ADMIN_EMAIL` /
    `INITIAL_ADMIN_PASSWORD` if (and only if) the `users` table is
    completely empty. Called once at app startup (see `app/main.py`).

    Safe to call on every startup: it's a no-op as soon as at least one
    user exists, so it never resets or overwrites an admin's password
    after the first run.
    """
    if not settings.INITIAL_ADMIN_EMAIL or not settings.INITIAL_ADMIN_PASSWORD:
        return

    with get_session() as session:
        if session.query(UserORM).first() is not None:
            return

    create_user(
        UserCreate(
            email=settings.INITIAL_ADMIN_EMAIL,
            password=settings.INITIAL_ADMIN_PASSWORD,
            role="Admin",
        )
    )


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with get_session() as session:
        session.query(UserORM).delete()
        session.commit()
