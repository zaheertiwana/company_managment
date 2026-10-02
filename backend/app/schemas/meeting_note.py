import uuid
from datetime import date, datetime

from pydantic import BaseModel


class MeetingNoteCreate(BaseModel):
    project_id: uuid.UUID | None = None
    title: str
    meeting_date: date
    # Employees invited to the meeting — each gets notified. "attendees" (free text)
    # stays available for people outside the system (e.g. a client contact).
    attendee_ids: list[uuid.UUID] | None = None
    attendees: str | None = None
    notes: str


class MeetingNoteUpdate(BaseModel):
    project_id: uuid.UUID | None = None
    title: str | None = None
    meeting_date: date | None = None
    # When provided, replaces the full invited-employee set — newly added people
    # are notified.
    attendee_ids: list[uuid.UUID] | None = None
    attendees: str | None = None
    notes: str | None = None


class MeetingNoteOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID | None
    title: str
    meeting_date: date
    attendee_ids: list[uuid.UUID]
    attendees: str | None
    notes: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
