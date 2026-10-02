import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.user import ResetPasswordRequest, UserOut, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("users", "read")),
) -> list[UserOut]:
    return await user_service.list_users(db)


@router.put("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("users", "write")),
) -> UserOut:
    return await user_service.update_user(db, current_user, user_id, payload)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("users", "write")),
) -> None:
    await user_service.delete_user(db, current_user, user_id)


@router.put("/{user_id}/unlock", response_model=UserOut)
async def unlock_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("users", "write")),
) -> UserOut:
    return await user_service.unlock_user(db, current_user, user_id)


@router.put("/{user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    user_id: uuid.UUID,
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> None:
    # Deliberately gated on is_super_admin, not the general "users" write permission —
    # resetting someone's password without their old one is a more exclusive power
    # than the usual admin role/active-status management.
    if not current_user.is_super_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the Super Admin can reset another account's password")
    await user_service.reset_password(db, current_user, user_id, payload.new_password)
