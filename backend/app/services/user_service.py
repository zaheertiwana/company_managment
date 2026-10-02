import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.security import hash_password
from app.models.user import User
from app.schemas.user import UserUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict


async def list_users(db: AsyncSession) -> list[User]:
    result = await db.execute(select(User).order_by(User.email))
    return list(result.scalars().all())


async def update_user(
    db: AsyncSession, current_user: CurrentUser, user_id: uuid.UUID, payload: UserUpdate
) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.id == current_user.id and payload.is_active is False:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own account")
    if user.is_super_admin:
        if payload.role is not None and payload.role != user.role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "The Super Admin role cannot be changed")
        if payload.is_active is False:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "The Super Admin cannot be deactivated")

    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(user, field) for field in changes}
    for field, value in changes.items():
        setattr(user, field, value)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="user",
        entity_id=user.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(user)
    return user


async def delete_user(db: AsyncSession, current_user: CurrentUser, user_id: uuid.UUID) -> None:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.is_super_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "The Super Admin cannot be deleted")
    if user.id == current_user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot delete your own account")

    # Users have no hard-delete / deleted_at column (unlike employees, clients, etc.) —
    # deactivating revokes login immediately, which is the real-world effect of "delete" here.
    user.is_active = False

    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="user",
        entity_id=user.id, old_value={"is_active": True}, new_value={"is_active": False},
    )
    await db.commit()


async def unlock_user(db: AsyncSession, current_user: CurrentUser, user_id: uuid.UUID) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    user.failed_login_attempts = 0
    user.locked_at = None

    await record_audit_log(
        db, user_id=current_user.id, action="unlock", entity_type="user",
        entity_id=user.id, old_value={"locked": True}, new_value={"locked": False},
    )
    await db.commit()
    await db.refresh(user)
    return user


async def reset_password(
    db: AsyncSession, current_user: CurrentUser, user_id: uuid.UUID, new_password: str
) -> None:
    """Super Admin only — sets a new password without needing the old one, and clears
    any lockout (a forgotten-password reset should also unlock the account)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if len(new_password) < 8:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "New password must be at least 8 characters")

    user.password_hash = hash_password(new_password)
    user.failed_login_attempts = 0
    user.locked_at = None

    await record_audit_log(
        db, user_id=current_user.id, action="reset_password", entity_type="user",
        entity_id=user.id, new_value={"reset_by": str(current_user.id)},
    )
    await db.commit()
