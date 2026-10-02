import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.models.employee import Employee
from app.models.message import Message
from app.models.user import User
from app.schemas.message import ConversationOut, DirectoryEntry, MessageCreate


async def search_directory(db: AsyncSession, current_user: CurrentUser, query: str) -> list[DirectoryEntry]:
    """Company-wide people search for starting a conversation — intentionally not
    restricted by the usual manager/team visibility rules, since anyone should be
    able to find and message any colleague."""
    like = f"%{query.strip()}%"
    result = await db.execute(
        select(Employee, User)
        .join(User, User.id == Employee.user_id)
        .where(
            Employee.deleted_at.is_(None),
            User.is_active.is_(True),
            User.id != current_user.id,
            or_(Employee.full_name.ilike(like), User.email.ilike(like)),
        )
        .order_by(Employee.full_name)
        .limit(20)
    )
    return [
        DirectoryEntry(
            user_id=user.id,
            employee_id=employee.id,
            full_name=employee.full_name,
            email=user.email,
            designation=employee.designation,
            photo_url=employee.photo_url,
        )
        for employee, user in result.all()
    ]


async def _directory_entries_by_user_id(db: AsyncSession, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, DirectoryEntry]:
    if not user_ids:
        return {}
    result = await db.execute(
        select(Employee, User).join(User, User.id == Employee.user_id).where(User.id.in_(user_ids))
    )
    return {
        user.id: DirectoryEntry(
            user_id=user.id,
            employee_id=employee.id,
            full_name=employee.full_name,
            email=user.email,
            designation=employee.designation,
            photo_url=employee.photo_url,
        )
        for employee, user in result.all()
    }


async def list_conversations(db: AsyncSession, current_user: CurrentUser) -> list[ConversationOut]:
    result = await db.execute(
        select(Message)
        .where(or_(Message.sender_id == current_user.id, Message.recipient_id == current_user.id))
        .order_by(Message.created_at.desc())
    )
    messages = list(result.scalars().all())

    last_by_counterpart: dict[uuid.UUID, Message] = {}
    unread_by_counterpart: dict[uuid.UUID, int] = {}
    for m in messages:
        counterpart = m.recipient_id if m.sender_id == current_user.id else m.sender_id
        if counterpart not in last_by_counterpart:
            last_by_counterpart[counterpart] = m
        if m.recipient_id == current_user.id and m.read_at is None:
            unread_by_counterpart[counterpart] = unread_by_counterpart.get(counterpart, 0) + 1

    entries = await _directory_entries_by_user_id(db, list(last_by_counterpart.keys()))

    conversations = []
    for counterpart_id, last_message in last_by_counterpart.items():
        entry = entries.get(counterpart_id)
        if entry is None:
            continue  # counterpart account was deleted/deactivated since
        conversations.append(
            ConversationOut(
                user_id=entry.user_id,
                employee_id=entry.employee_id,
                full_name=entry.full_name,
                email=entry.email,
                designation=entry.designation,
                photo_url=entry.photo_url,
                last_message=last_message.body,
                last_message_at=last_message.created_at,
                last_message_from_me=last_message.sender_id == current_user.id,
                unread_count=unread_by_counterpart.get(counterpart_id, 0),
            )
        )

    conversations.sort(key=lambda c: c.last_message_at, reverse=True)
    return conversations


async def unread_count(db: AsyncSession, current_user: CurrentUser) -> int:
    result = await db.execute(
        select(func.count(Message.id)).where(
            Message.recipient_id == current_user.id, Message.read_at.is_(None)
        )
    )
    return result.scalar_one()


async def get_thread(db: AsyncSession, current_user: CurrentUser, other_user_id: uuid.UUID) -> list[Message]:
    result = await db.execute(
        select(Message)
        .where(
            or_(
                and_(Message.sender_id == current_user.id, Message.recipient_id == other_user_id),
                and_(Message.sender_id == other_user_id, Message.recipient_id == current_user.id),
            )
        )
        .order_by(Message.created_at)
    )
    messages = list(result.scalars().all())

    await db.execute(
        update(Message)
        .where(
            Message.sender_id == other_user_id,
            Message.recipient_id == current_user.id,
            Message.read_at.is_(None),
        )
        .values(read_at=datetime.now(timezone.utc))
    )
    await db.commit()

    return messages


async def send_message(db: AsyncSession, current_user: CurrentUser, payload: MessageCreate) -> Message:
    if payload.recipient_id == current_user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can't message yourself")

    result = await db.execute(
        select(User.id).where(User.id == payload.recipient_id, User.is_active.is_(True))
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Recipient not found")

    message = Message(sender_id=current_user.id, recipient_id=payload.recipient_id, body=payload.body)
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message
