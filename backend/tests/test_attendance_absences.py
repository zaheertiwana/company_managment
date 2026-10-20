from datetime import date

import pytest

from app.models.attendance import Attendance
from app.models.enums import AttendanceStatus, LeaveStatus, LeaveType, UserRole
from app.models.leave import LeaveRequest
from app.services.attendance_service import ensure_weekday_absences
from sqlalchemy import select

pytestmark = pytest.mark.asyncio


async def test_marks_absent_for_weekday_without_checkin(db_session, make_user_employee, monkeypatch):
    _, worker = await make_user_employee(
        "worker@t.dev", UserRole.EMPLOYEE, employee_code="W1", joining_date=date(2026, 1, 1)
    )
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", joining_date=date(2026, 1, 1))

    monday = date(2026, 10, 19)
    monkeypatch.setattr(
        "app.services.attendance_service.latest_absence_eligible_date",
        lambda *_args, **_kwargs: monday,
    )

    created = await ensure_weekday_absences(db_session, lookback_days=0)
    assert created == 1

    rows = (
        await db_session.execute(select(Attendance).where(Attendance.work_date == monday))
    ).scalars().all()
    assert len(rows) == 1
    assert rows[0].employee_id == worker.id
    assert rows[0].status == AttendanceStatus.ABSENT
    assert rows[0].check_in_time is None


async def test_does_not_mark_weekend(db_session, make_user_employee, monkeypatch):
    await make_user_employee(
        "worker@t.dev", UserRole.EMPLOYEE, employee_code="W2", joining_date=date(2026, 1, 1)
    )
    saturday = date(2026, 10, 24)
    monkeypatch.setattr(
        "app.services.attendance_service.latest_absence_eligible_date",
        lambda *_args, **_kwargs: saturday,
    )

    created = await ensure_weekday_absences(db_session, lookback_days=0)
    assert created == 0


async def test_skips_approved_leave(db_session, make_user_employee, monkeypatch):
    _, worker = await make_user_employee(
        "worker@t.dev", UserRole.EMPLOYEE, employee_code="W3", joining_date=date(2026, 1, 1)
    )
    monday = date(2026, 10, 19)
    db_session.add(
        LeaveRequest(
            employee_id=worker.id,
            leave_type=LeaveType.CASUAL,
            start_date=monday,
            end_date=monday,
            status=LeaveStatus.APPROVED,
        )
    )
    await db_session.commit()

    monkeypatch.setattr(
        "app.services.attendance_service.latest_absence_eligible_date",
        lambda *_args, **_kwargs: monday,
    )

    created = await ensure_weekday_absences(db_session, lookback_days=0)
    assert created == 0
