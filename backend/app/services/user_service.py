"""
Database-backed data access + business logic for authentication.

Mirrors the pattern in `app/services/target_service.py` -- a thin
layer between the API routes and `UserORM`, converting to/from the
Pydantic `User` domain model.
"""

from __future__ import annotations

from typing import Optional

from app.core.security import hash_password, verify_password
from app.db.base import get_session
from app.db.models import UserORM
from app.models.user import User
from app.schemas.auth import RegisterRequest


class UserAlreadyExistsError(Exception):
    def __init__(self, email: str):
        self.email = email
        super().__init__(f"An account with email '{email}' already exists.")


class InvalidCredentialsError(Exception):
    def __init__(self):
        super().__init__("Incorrect email or password.")


class UserNotFoundError(Exception):
    def __init__(self, user_id: str):
        self.user_id = user_id
        super().__init__(f"User '{user_id}' was not found.")


def _to_domain(row: UserORM) -> User:
    return User(
        id=row.id,
        email=row.email,
        full_name=row.full_name,
        hashed_password=row.hashed_password,
        created_at=row.created_at,
    )


def get_user_by_email(email: str) -> Optional[User]:
    with get_session() as session:
        row = session.query(UserORM).filter(UserORM.email == email).first()
        return _to_domain(row) if row is not None else None


def get_user(user_id: str) -> User:
    with get_session() as session:
        row = session.get(UserORM, user_id)
        if row is None:
            raise UserNotFoundError(user_id)
        return _to_domain(row)


def register_user(payload: RegisterRequest) -> User:
    if get_user_by_email(payload.email) is not None:
        raise UserAlreadyExistsError(payload.email)

    with get_session() as session:
        row = UserORM(
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return _to_domain(row)


def authenticate_user(email: str, password: str) -> User:
    user = get_user_by_email(email)
    if user is None or not verify_password(password, user.hashed_password):
        raise InvalidCredentialsError()
    return user


def _reset_store_for_tests() -> None:
    with get_session() as session:
        session.query(UserORM).delete()
        session.commit()