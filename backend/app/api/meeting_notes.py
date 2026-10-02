import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.meeting_note import MeetingNoteCreate, MeetingNoteOut, MeetingNoteUpdate
from app.services import meeting_note_service

router = APIRouter(prefix="/api/meeting-notes", tags=["meeting-notes"])


@router.get("", response_model=list[MeetingNoteOut])
async def list_meeting_notes(
    project_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("meeting_notes", "read")),
) -> list[MeetingNoteOut]:
    return await meeting_note_service.list_meeting_notes(db, current_user, scope, project_id)


@router.post("", response_model=MeetingNoteOut, status_code=status.HTTP_201_CREATED)
async def create_meeting_note(
    payload: MeetingNoteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("meeting_notes", "write")),
) -> MeetingNoteOut:
    return await meeting_note_service.create_meeting_note(db, current_user, payload)


@router.put("/{note_id}", response_model=MeetingNoteOut)
async def update_meeting_note(
    note_id: uuid.UUID,
    payload: MeetingNoteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("meeting_notes", "write")),
) -> MeetingNoteOut:
    note = await meeting_note_service.get_meeting_note(db, note_id)
    if note is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Meeting note not found")
    return await meeting_note_service.update_meeting_note(db, current_user, scope, note, payload)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meeting_note(
    note_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("meeting_notes", "write")),
) -> None:
    note = await meeting_note_service.get_meeting_note(db, note_id)
    if note is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Meeting note not found")
    await meeting_note_service.delete_meeting_note(db, current_user, scope, note)
