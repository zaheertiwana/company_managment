import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import Priority, TaskStatus


class TaskCreate(BaseModel):
    project_id: uuid.UUID
    title: str
    description: str | None = None
    assigned_to: uuid.UUID | None = None
    priority: Priority = Priority.MEDIUM
    start_date: date | None = None
    due_date: date | None = None
    estimated_hours: float | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    assigned_to: uuid.UUID | None = None
    priority: Priority | None = None
    status: TaskStatus | None = None
    start_date: date | None = None
    due_date: date | None = None
    estimated_hours: float | None = None
    actual_hours: float | None = None


class TaskOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    assigned_to: uuid.UUID | None
    created_by: uuid.UUID
    priority: Priority
    status: TaskStatus
    start_date: date | None
    due_date: date | None
    completed_date: date | None
    estimated_hours: float | None
    actual_hours: float | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
