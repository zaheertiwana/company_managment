import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.meeting_attendee import MeetingAttendee
from app.models.meeting_note import MeetingNote
from app.models.project import Project
from app.schemas.meeting_note import MeetingNoteCreate, MeetingNoteUpdate
from app.services.audit import record_audit_log
from app.services.notification_service import notify_employee
from app.utils.serialization import jsonable_dict


async def _get_project(db: AsyncSession, project_id: uuid.UUID) -> Project | None:
    result = await db.execute(select(Project).where(Project.id == project_id))
    return result.scalar_one_or_none()


async def _get_attendee_ids(db: AsyncSession, meeting_note_id: uuid.UUID) -> list[uuid.UUID]:
    result = await db.execute(
        select(MeetingAttendee.employee_id).where(MeetingAttendee.meeting_note_id == meeting_note_id)
    )
    return [row[0] for row in result.all()]


async def _attach_attendee_ids(db: AsyncSession, notes: list[MeetingNote]) -> list[MeetingNote]:
    if not notes:
        return notes
    note_ids = [n.id for n in notes]
    result = await db.execute(
        select(MeetingAttendee.meeting_note_id, MeetingAttendee.employee_id).where(
            MeetingAttendee.meeting_note_id.in_(note_ids)
        )
    )
    by_note: dict[uuid.UUID, list[uuid.UUID]] = {}
    for note_id, employee_id in result.all():
        by_note.setdefault(note_id, []).append(employee_id)
    for n in notes:
        n.attendee_ids = by_note.get(n.id, [])  # type: ignore[attr-defined]
    return notes


async def _set_attendees_and_notify(
    db: AsyncSession, note: MeetingNote, attendee_ids: list[uuid.UUID], previous_ids: set[uuid.UUID]
) -> None:
    await db.execute(delete(MeetingAttendee).where(MeetingAttendee.meeting_note_id == note.id))
    for employee_id in attendee_ids:
        db.add(MeetingAttendee(meeting_note_id=note.id, employee_id=employee_id))
    await db.flush()

    newly_invited = [eid for eid in attendee_ids if eid not in previous_ids]
    for employee_id in newly_invited:
        await notify_employee(
            db, employee_id,
            type="meeting_scheduled",
            title="You're invited to a meeting",
            message=f"{note.title} on {note.meeting_date.isoformat()}.",
            entity_type="meeting_note", entity_id=note.id,
        )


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
    notes = list(result.scalars().all())
    return await _attach_attendee_ids(db, notes)


async def get_meeting_note(db: AsyncSession, note_id: uuid.UUID) -> MeetingNote | None:
    result = await db.execute(select(MeetingNote).where(MeetingNote.id == note_id))
    note = result.scalar_one_or_none()
    if note is not None:
        note.attendee_ids = await _get_attendee_ids(db, note.id)  # type: ignore[attr-defined]
    return note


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

    data = payload.model_dump(exclude={"attendee_ids"})
    note = MeetingNote(created_by=current_user.employee_id, **data)
    db.add(note)
    await db.flush()

    attendee_ids = list(dict.fromkeys(payload.attendee_ids or []))
    if attendee_ids:
        await _set_attendees_and_notify(db, note, attendee_ids, previous_ids=set())

    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="meeting_note",
        entity_id=note.id, new_value={"title": note.title},
    )
    await db.commit()
    await db.refresh(note)
    note.attendee_ids = attendee_ids  # type: ignore[attr-defined]
    return note


async def update_meeting_note(
    db: AsyncSession, current_user: CurrentUser, scope: Scope, note: MeetingNote, payload: MeetingNoteUpdate
) -> MeetingNote:
    await _check_access(db, current_user, scope, note)

    changes = payload.model_dump(exclude_unset=True, exclude={"attendee_ids"})
    old_value = {field: getattr(note, field) for field in changes}
    for field, value in changes.items():
        setattr(note, field, value)

    new_attendee_ids: list[uuid.UUID] | None = None
    if payload.attendee_ids is not None:
        previous_ids = set(await _get_attendee_ids(db, note.id))
        new_attendee_ids = list(dict.fromkeys(payload.attendee_ids))
        await _set_attendees_and_notify(db, note, new_attendee_ids, previous_ids)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="meeting_note",
        entity_id=note.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(note)
    note.attendee_ids = (  # type: ignore[attr-defined]
        new_attendee_ids if new_attendee_ids is not None else await _get_attendee_ids(db, note.id)
    )
    return note


async def delete_meeting_note(db: AsyncSession, current_user: CurrentUser, scope: Scope, note: MeetingNote) -> None:
    await _check_access(db, current_user, scope, note)
    await db.delete(note)
    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="meeting_note",
        entity_id=note.id, old_value={"title": note.title}, new_value=None,
    )
    await db.commit()
