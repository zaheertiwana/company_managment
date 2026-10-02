import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.models.user import User

MAX_FAILED_LOGIN_ATTEMPTS = 3
LOCKED_MESSAGE = (
    "Your account has been locked after multiple failed login attempts. "
    "Please contact your Admin or HR to have it unlocked."
)


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User:
    """Raises ValueError with a user-facing message on any failed login."""
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise ValueError("Invalid email or password")

    # The Super Admin is exempt from lockout entirely — there must always be a way in.
    if not user.is_super_admin and user.locked_at is not None:
        raise ValueError(LOCKED_MESSAGE)

    if not verify_password(password, user.password_hash):
        if not user.is_super_admin:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
                user.locked_at = datetime.now(timezone.utc)
            await db.commit()
        raise ValueError("Invalid email or password")

    if user.failed_login_attempts:
        user.failed_login_attempts = 0
        await db.commit()
    return user


def issue_tokens(user: User) -> tuple[str, str]:
    return (
        create_access_token(str(user.id), user.role.value),
        create_refresh_token(str(user.id), user.role.value),
    )


async def refresh_access_token(db: AsyncSession, refresh_token: str) -> tuple[str, str]:
    payload = decode_token(refresh_token, "refresh")
    user_id = uuid.UUID(payload["sub"])
    result = await db.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None:
        raise ValueError("User not found or inactive")
    return issue_tokens(user)


async def change_own_password(
    db: AsyncSession, current_user: CurrentUser, old_password: str, new_password: str
) -> None:
    result = await db.execute(select(User).where(User.id == current_user.id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if not verify_password(old_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    if len(new_password) < 8:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "New password must be at least 8 characters")

    user.password_hash = hash_password(new_password)
    await db.commit()
