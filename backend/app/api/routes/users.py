"""
User Management endpoints (Admin only).

Every route here requires the Admin role -- see
`app/api/deps.py::require_role`. This is deliberately the only place
in the API where a role can be assigned or changed; there is no
self-service "become an Admin" path anywhere else.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import require_role
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.auth import UserCreate, UserListResponse, UserRead, UserUpdate
from app.services import auth_service
from app.services.auth_service import EmailAlreadyRegisteredError, UserNotFoundError

logger = get_logger(__name__)

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(require_role("Admin"))],
)


@router.get(
    "",
    response_model=UserListResponse,
    summary="List users",
)
def get_users() -> UserListResponse:
    items = auth_service.list_users()
    return UserListResponse(items=items, count=len(items))


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
)
def create_user(payload: UserCreate) -> UserRead:
    try:
        user = auth_service.create_user(payload)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    logger.info("User created: %s (%s, role=%s)", user.id, user.email, user.role)
    return user


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    summary="Update a user's role or active status",
)
def update_user(
    user_id: str,
    payload: UserUpdate,
    current_user: User = Depends(require_role("Admin")),
) -> UserRead:
    if user_id == current_user.id and payload.is_active is False:
        # An Admin can still demote their own role (another Admin can
        # re-promote them), but locking themselves out entirely would
        # leave nobody able to reverse it if they're the only Admin --
        # deactivate a different Admin account instead.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account.",
        )
    try:
        user = auth_service.update_user(user_id, payload)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("User updated: %s", user.id)
    return user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a user",
)
def delete_user(user_id: str, current_user: User = Depends(require_role("Admin"))) -> None:
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account.",
        )
    try:
        auth_service.delete_user(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    logger.info("User deleted: %s", user_id)
