import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import AttendanceStatus


class AttendanceUpdate(BaseModel):
    """Admin/HR correction of an existing record — not for self-service check-in/out."""

    check_in_time: datetime | None = None
    check_out_time: datetime | None = None
    status: AttendanceStatus | None = None
    notes: str | None = None


class AttendanceOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    work_date: date
    check_in_time: datetime | None
    check_out_time: datetime | None
    total_minutes: int | None
    status: AttendanceStatus
    notes: str | None

    model_config = {"from_attributes": True}
