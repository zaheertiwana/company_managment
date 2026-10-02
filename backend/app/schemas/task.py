import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import Priority, TaskStatus


class TaskCreate(BaseModel):
    project_id: uuid.UUID
    title: str
    description: str | None = None
    # The full set of employees working on this task (replaces the old single
    # assigned_to field — a task can now have multiple assignees).
    assignee_ids: list[uuid.UUID] | None = None
    # Optional checkpoint this task belongs to (must be in the same project).
    milestone_id: uuid.UUID | None = None
    priority: Priority = Priority.MEDIUM
    start_date: date | None = None
    due_date: date | None = None
    estimated_hours: float | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    # When provided, replaces the task's full assignee set.
    assignee_ids: list[uuid.UUID] | None = None
    milestone_id: uuid.UUID | None = None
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
    # Kept for backward compatibility — always the first id in assignee_ids (or
    # null). New code should use assignee_ids.
    assigned_to: uuid.UUID | None
    assignee_ids: list[uuid.UUID]
    milestone_id: uuid.UUID | None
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
