import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.database import get_db
from app.schemas.message import ConversationOut, DirectoryEntry, MessageCreate, MessageOut
from app.services import message_service

router = APIRouter(prefix="/api/messages", tags=["messages"])


@router.get("/directory", response_model=list[DirectoryEntry])
async def search_directory(
    q: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[DirectoryEntry]:
    return await message_service.search_directory(db, current_user, q)


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[ConversationOut]:
    return await message_service.list_conversations(db, current_user)


@router.get("/unread-count")
async def unread_count(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> dict[str, int]:
    count = await message_service.unread_count(db, current_user)
    return {"count": count}


@router.get("/with/{other_user_id}", response_model=list[MessageOut])
async def get_thread(
    other_user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[MessageOut]:
    return await message_service.get_thread(db, current_user, other_user_id)


@router.post("", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
async def send_message(
    payload: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> MessageOut:
    return await message_service.send_message(db, current_user, payload)
