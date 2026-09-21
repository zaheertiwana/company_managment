import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.models.employee import Employee
from app.models.notification import Notification


async def notify_employee(
    db: AsyncSession,
    employee_id: uuid.UUID | None,
    *,
    type: str,
    title: str,
    message: str | None = None,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
) -> None:
    """Fire-and-forget in-app notification. Resolves the employee's user_id and writes
    a row in the same transaction as the triggering action (caller commits)."""
    if employee_id is None:
        return
    result = await db.execute(select(Employee.user_id).where(Employee.id == employee_id))
    user_id = result.scalar_one_or_none()
    if user_id is None:
        return
    db.add(Notification(
        user_id=user_id, type=type, title=title, message=message,
        entity_type=entity_type, entity_id=entity_id,
    ))


async def list_notifications(db: AsyncSession, current_user: CurrentUser, *, unread_only: bool = False) -> list[Notification]:
    query = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        query = query.where(Notification.is_read.is_(False))
    result = await db.execute(query.order_by(Notification.created_at.desc()))
    return list(result.scalars().all())


async def mark_read(db: AsyncSession, current_user: CurrentUser, notification_id: uuid.UUID) -> Notification:
    result = await db.execute(
        select(Notification).where(Notification.id == notification_id, Notification.user_id == current_user.id)
    )
    notification = result.scalar_one_or_none()
    if notification is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    notification.is_read = True
    await db.commit()
    await db.refresh(notification)
    return notification


async def mark_all_read(db: AsyncSession, current_user: CurrentUser) -> None:
    result = await db.execute(
        select(Notification).where(Notification.user_id == current_user.id, Notification.is_read.is_(False))
    )
    for notification in result.scalars().all():
        notification.is_read = True
    await db.commit()
