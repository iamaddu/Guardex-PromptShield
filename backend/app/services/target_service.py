"""
In-memory data access + business logic for Targets.

There is no database yet (PostgreSQL comes later). Targets are held
in a simple process-local list. This is intentionally isolated behind
a small function-based service API so that swapping in a real
repository/ORM later only requires changing this module — routes and
schemas stay the same.
"""

from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock

from app.models.target import Target
from app.schemas.target import TargetCreate, TargetUpdate


class TargetNotFoundError(Exception):
    """Raised when a target id does not exist in the store."""

    def __init__(self, target_id: str):
        self.target_id = target_id
        super().__init__(f"Target '{target_id}' was not found.")


# --- In-memory store ---
# A dict keyed by id gives O(1) lookups for get/update/delete while
# `list_targets` still returns them in insertion order (dicts preserve
# insertion order in Python 3.7+).
_store: dict[str, Target] = {}
_lock = Lock()


def list_targets() -> list[Target]:
    with _lock:
        return list(_store.values())


def get_target(target_id: str) -> Target:
    with _lock:
        target = _store.get(target_id)
    if target is None:
        raise TargetNotFoundError(target_id)
    return target


def create_target(payload: TargetCreate) -> Target:
    target = Target(**payload.model_dump())
    with _lock:
        _store[target.id] = target
    return target


def update_target(target_id: str, payload: TargetUpdate) -> Target:
    with _lock:
        existing = _store.get(target_id)
        if existing is None:
            raise TargetNotFoundError(target_id)

        updates = payload.model_dump(exclude_unset=True)
        updated = existing.model_copy(
            update={**updates, "updated_at": datetime.now(timezone.utc)}
        )
        _store[target_id] = updated
        return updated


def delete_target(target_id: str) -> None:
    with _lock:
        if target_id not in _store:
            raise TargetNotFoundError(target_id)
        del _store[target_id]


def _reset_store_for_tests() -> None:
    """Test-only helper to clear state between test cases."""
    with _lock:
        _store.clear()
