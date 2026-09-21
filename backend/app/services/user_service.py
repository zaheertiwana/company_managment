import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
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
