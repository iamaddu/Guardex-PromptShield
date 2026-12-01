"""
Database-backed data access + business logic for Targets.

Targets are persisted via SQLAlchemy (see `app/db/base.py` and
`app/db/models.py`). This module is the only place that knows a
database is involved — routes and schemas are unchanged, and every
public function here still takes/returns the same Pydantic `Target`
model as before the DB swap.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.db.base import get_session
from app.db.models import TargetORM
from app.models.target import Target
from app.schemas.target import TargetCreate, TargetUpdate


class TargetNotFoundError(Exception):
    """Raised when a target id does not exist in the store."""

    def __init__(self, target_id: str):
        self.target_id = target_id
        super().__init__(f"Target '{target_id}' was not found.")


def _to_domain(row: TargetORM) -> Target:
    return Target(
        id=row.id,
        name=row.name,
        description=row.description,
        purpose=getattr(row, "purpose", None),
        expected_behavior=getattr(row, "expected_behavior", None),
        chatbot_url=row.chatbot_url,
        auth_required=row.auth_required,
        status=row.status,
        # Defensive fallback for a row from before this column existed
        # (the auto-migration in app/db/base.py adds it as NULL, not
        # `[]`, for pre-existing rows) -- same pattern as
        # payload_service._to_domain()'s handling of `categories`.
        recommended_categories=list(getattr(row, "recommended_categories", None) or []),
        input_selector=row.input_selector,
        response_selector=row.response_selector,
        send_button_selector=row.send_button_selector,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def list_targets() -> list[Target]:
    with get_session() as session:
        rows = session.query(TargetORM).order_by(TargetORM.created_at).all()
        return [_to_domain(row) for row in rows]


def get_target(target_id: str) -> Target:
    with get_session() as session:
        row = session.get(TargetORM, target_id)
        if row is None:
            raise TargetNotFoundError(target_id)
        return _to_domain(row)


def create_target(payload: TargetCreate) -> Target:
    target = Target(**payload.model_dump())
    with get_session() as session:
        row = TargetORM(**target.model_dump())
        session.add(row)
        session.commit()
        session.refresh(row)
        return _to_domain(row)


def update_target(target_id: str, payload: TargetUpdate) -> Target:
    with get_session() as session:
        row = session.get(TargetORM, target_id)
        if row is None:
            raise TargetNotFoundError(target_id)

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(row, field, value)
        row.updated_at = datetime.now(timezone.utc)

        session.commit()
        session.refresh(row)
        return _to_domain(row)


def save_target_analysis(target_id: str, recommended_categories: list[str]) -> Target:
    """
    Persists the result of Target Analysis (see
    `target_analysis_service.analyze_target`). Only ever called from
    `POST /targets/{id}/analyze` -- never part of the normal
    create/update path, so it can't be set or overwritten by a regular
    `TargetUpdate` request.
    """
    with get_session() as session:
        row = session.get(TargetORM, target_id)
        if row is None:
            raise TargetNotFoundError(target_id)
        row.recommended_categories = recommended_categories
        row.updated_at = datetime.now(timezone.utc)
        session.commit()
        session.refresh(row)
        return _to_domain(row)


def delete_target(target_id: str) -> None:
    with get_session() as session:
        row = session.get(TargetORM, target_id)
        if row is None:
            raise TargetNotFoundError(target_id)
        session.delete(row)
        session.commit()


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with get_session() as session:
        session.query(TargetORM).delete()
        session.commit()