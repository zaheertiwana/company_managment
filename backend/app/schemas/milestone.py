import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import MilestoneStatus


class MilestoneCreate(BaseModel):
    project_id: uuid.UUID
    title: str
    description: str | None = None
    # When omitted, the milestone is appended after the project's current last step.
    sequence: int | None = None
    due_date: date | None = None
    status: MilestoneStatus = MilestoneStatus.NOT_STARTED
    progress_percentage: int = Field(default=0, ge=0, le=100)


class MilestoneUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    sequence: int | None = None
    due_date: date | None = None
    status: MilestoneStatus | None = None
    progress_percentage: int | None = Field(default=None, ge=0, le=100)


class MilestoneOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    sequence: int
    due_date: date | None
    created_by: uuid.UUID
    status: MilestoneStatus
    progress_percentage: int
    task_count: int
    completed_task_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
