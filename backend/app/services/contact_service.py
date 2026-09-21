from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact_message import ContactMessage
from app.schemas.contact import ContactMessageCreate


async def create_contact_message(db: AsyncSession, payload: ContactMessageCreate) -> ContactMessage:
    message = ContactMessage(**payload.model_dump())
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message


async def list_contact_messages(db: AsyncSession) -> list[ContactMessage]:
    result = await db.execute(select(ContactMessage).order_by(ContactMessage.created_at.desc()))
    return list(result.scalars().all())
