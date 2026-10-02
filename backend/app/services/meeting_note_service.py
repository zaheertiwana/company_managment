import uuid

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.meeting_note import MeetingNote
from app.models.project import Project
from app.schemas.meeting_note import MeetingNoteCreate, MeetingNoteUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict


async def _get_project(db: AsyncSession, project_id: uuid.UUID) -> Project | None:
    result = await db.execute(select(Project).where(Project.id == project_id))
    return result.scalar_one_or_none()


async def list_meeting_notes(
    db: AsyncSession, current_user: CurrentUser, scope: Scope, project_id: uuid.UUID | None = None
) -> list[MeetingNote]:
    query = select(MeetingNote)
    if scope == Scope.TEAM:
        # A manager sees notes for projects they manage, plus their own standalone notes.
        query = query.outerjoin(Project, Project.id == MeetingNote.project_id).where(
            or_(
                Project.manager_id == current_user.employee_id,
                (MeetingNote.project_id.is_(None)) & (MeetingNote.created_by == current_user.employee_id),
            )
        )
    if project_id is not None:
        query = query.where(MeetingNote.project_id == project_id)
    result = await db.execute(query.order_by(MeetingNote.meeting_date.desc()))
    return list(result.scalars().all())


async def get_meeting_note(db: AsyncSession, note_id: uuid.UUID) -> MeetingNote | None:
    result = await db.execute(select(MeetingNote).where(MeetingNote.id == note_id))
    return result.scalar_one_or_none()


async def _check_access(db: AsyncSession, current_user: CurrentUser, scope: Scope, note: MeetingNote) -> None:
    if scope == Scope.ALL:
        return
    if note.project_id is not None:
        project = await _get_project(db, note.project_id)
        if project is not None and project.manager_id == current_user.employee_id:
            return
    elif note.created_by == current_user.employee_id:
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to access this meeting note")


async def create_meeting_note(
    db: AsyncSession, current_user: CurrentUser, payload: MeetingNoteCreate
) -> MeetingNote:
    if current_user.employee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No employee profile linked to this account")

    note = MeetingNote(created_by=current_user.employee_id, **payload.model_dump())
    db.add(note)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="meeting_note",
        entity_id=note.id, new_value={"title": note.title},
    )
    await db.commit()
    await db.refresh(note)
    return note


async def update_meeting_note(
    db: AsyncSession, current_user: CurrentUser, scope: Scope, note: MeetingNote, payload: MeetingNoteUpdate
) -> MeetingNote:
    await _check_access(db, current_user, scope, note)

    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(note, field) for field in changes}
    for field, value in changes.items():
        setattr(note, field, value)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="meeting_note",
        entity_id=note.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(note)
    return note


async def delete_meeting_note(db: AsyncSession, current_user: CurrentUser, scope: Scope, note: MeetingNote) -> None:
    await _check_access(db, current_user, scope, note)
    await db.delete(note)
    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="meeting_note",
        entity_id=note.id, old_value={"title": note.title}, new_value=None,
    )
    await db.commit()
