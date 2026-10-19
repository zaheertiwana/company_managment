import uuid
from datetime import date, datetime

from pydantic import BaseModel, computed_field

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

    @computed_field
    @property
    def late_minutes(self) -> int | None:
        """Minutes after 10:00. Null when on time (≤10:30) or no check-in."""
        # Lazy import avoids a circular dependency with attendance_service.
        from app.services.attendance_service import LATE_THRESHOLD_MINUTES, minutes_late_for_checkin

        minutes = minutes_late_for_checkin(self.check_in_time)
        if minutes is None or minutes <= LATE_THRESHOLD_MINUTES:
            return None
        return minutes

    @computed_field
    @property
    def skipped_minutes(self) -> int | None:
        """Minutes short of the full 7-hour shift. Null when complete or not checked out."""
        from app.services.attendance_service import skipped_minutes_for_shift

        return skipped_minutes_for_shift(self.total_minutes)
