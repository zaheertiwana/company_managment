from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.database import get_db
from app.models.enums import UserRole
from app.schemas.contact import ContactMessageOut
from app.services import contact_service

router = APIRouter(prefix="/api/contact-messages", tags=["contact-messages"])


@router.get("", response_model=list[ContactMessageOut])
async def list_contact_messages(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[ContactMessageOut]:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only ADMIN may view contact messages")
    return await contact_service.list_contact_messages(db)
