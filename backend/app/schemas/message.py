import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    recipient_id: uuid.UUID
    body: str = Field(min_length=1, max_length=4000)


class MessageOut(BaseModel):
    id: uuid.UUID
    sender_id: uuid.UUID
    recipient_id: uuid.UUID
    body: str
    created_at: datetime
    read_at: datetime | None

    model_config = {"from_attributes": True}


class DirectoryEntry(BaseModel):
    user_id: uuid.UUID
    employee_id: uuid.UUID | None
    full_name: str
    email: str
    designation: str | None
    photo_url: str | None


class ConversationOut(BaseModel):
    user_id: uuid.UUID
    employee_id: uuid.UUID | None
    full_name: str
    email: str
    designation: str | None
    photo_url: str | None
    last_message: str
    last_message_at: datetime
    last_message_from_me: bool
    unread_count: int
