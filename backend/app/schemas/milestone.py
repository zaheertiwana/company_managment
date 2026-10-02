import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import MilestoneStatus


class MilestoneCreate(BaseModel):
    project_id: uuid.UUID
    title: str
    description: str | None = None
    # When omitted, the milestone is appended after the project's current last step.
    sequence: int | None = None
    due_date: date | None = None


class MilestoneUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    sequence: int | None = None
    due_date: date | None = None


class MilestoneOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    sequence: int
    due_date: date | None
    created_by: uuid.UUID
    # Derived from the milestone's tasks — never stored directly.
    status: MilestoneStatus
    task_count: int
    completed_task_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
