import uuid
from datetime import date, datetime

from pydantic import BaseModel


class MeetingNoteCreate(BaseModel):
    project_id: uuid.UUID | None = None
    title: str
    meeting_date: date
    attendees: str | None = None
    notes: str


class MeetingNoteUpdate(BaseModel):
    project_id: uuid.UUID | None = None
    title: str | None = None
    meeting_date: date | None = None
    attendees: str | None = None
    notes: str | None = None


class MeetingNoteOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID | None
    title: str
    meeting_date: date
    attendees: str | None
    notes: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
