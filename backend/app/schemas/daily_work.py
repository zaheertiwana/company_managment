import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import DailyWorkStatus


class DailyWorkCreate(BaseModel):
    # Simple submit: description + date. Other fields are optional/defaulted.
    work_date: date
    description: str
    project_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    # Only honored for ALL-scope callers (HR) logging on behalf of someone else;
    # ignored (forced to the caller's own id) for OWN-scope callers.
    employee_id: uuid.UUID | None = None
    hours_worked: float = 0
    status: DailyWorkStatus = DailyWorkStatus.IN_PROGRESS
    progress_percentage: int | None = None
    blockers: str | None = None
    notes: str | None = None


class DailyWorkEdit(BaseModel):
    """Named Edit (not Update) to avoid clashing with the DailyWorkUpdate model class."""

    description: str | None = None
    work_date: date | None = None
    hours_worked: float | None = None
    status: DailyWorkStatus | None = None
    progress_percentage: int | None = None
    blockers: str | None = None
    notes: str | None = None


class DailyWorkOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    project_id: uuid.UUID | None
    task_id: uuid.UUID | None
    work_date: date
    description: str
    hours_worked: float
    status: DailyWorkStatus
    progress_percentage: int | None
    blockers: str | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
