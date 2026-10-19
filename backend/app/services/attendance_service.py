import uuid
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.config import settings
from app.models.attendance import Attendance
from app.models.employee import Employee
from app.models.enums import AttendanceStatus
from app.schemas.attendance import AttendanceUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict

# Office shift is 10:00–17:00 local time (7 hours). Arriving 30+ minutes late marks
# the day LATE; arriving 3+ hours late marks it HALF_DAY outright (checking in that
# late means there's no realistic way to put in a full day).
WORK_START_TIME = time(10, 0)
WORK_END_TIME = time(17, 0)
SHIFT_MINUTES = (WORK_END_TIME.hour * 60 + WORK_END_TIME.minute) - (
    WORK_START_TIME.hour * 60 + WORK_START_TIME.minute
)
LATE_THRESHOLD_MINUTES = 30
HALF_DAY_LATE_THRESHOLD_MINUTES = 180
# Checking out with fewer than half a shift worked (regardless of when the day
# started) also downgrades the day to HALF_DAY.
HALF_DAY_MINUTES = SHIFT_MINUTES // 2
BUSINESS_TZ = ZoneInfo(settings.business_timezone)


def _initial_status_for_checkin(local_check_in: datetime) -> AttendanceStatus:
    work_start = local_check_in.replace(
        hour=WORK_START_TIME.hour, minute=WORK_START_TIME.minute, second=0, microsecond=0
    )
    minutes_late = max(0, int((local_check_in - work_start).total_seconds() // 60))
    if minutes_late >= HALF_DAY_LATE_THRESHOLD_MINUTES:
        return AttendanceStatus.HALF_DAY
    if minutes_late >= LATE_THRESHOLD_MINUTES:
        return AttendanceStatus.LATE
    return AttendanceStatus.PRESENT


async def _get_today_row(db: AsyncSession, employee_id: uuid.UUID, work_date: date) -> Attendance | None:
    result = await db.execute(
        select(Attendance).where(Attendance.employee_id == employee_id, Attendance.work_date == work_date)
    )
    return result.scalar_one_or_none()


async def check_in(
    db: AsyncSession, current_user: CurrentUser, target_employee_id: uuid.UUID | None = None
) -> Attendance:
    employee_id = target_employee_id or current_user.employee_id
    if employee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No employee profile linked to this account")

    now = datetime.now(timezone.utc)
    local_now = now.astimezone(BUSINESS_TZ)
    today = local_now.date()
    existing = await _get_today_row(db, employee_id, today)

    if existing is not None and existing.check_in_time is not None and existing.check_out_time is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked in today")
    if existing is not None and existing.check_out_time is not None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Attendance already completed for today")

    initial_status = _initial_status_for_checkin(local_now)
    row = existing or Attendance(employee_id=employee_id, work_date=today)
    row.check_in_time = now
    row.status = initial_status
    db.add(row)
    await db.flush()

    await record_audit_log(
        db, user_id=current_user.id, action="check_in", entity_type="attendance",
        entity_id=row.id, new_value={"check_in_time": now.isoformat(), "status": initial_status.value},
    )
    await db.commit()
    await db.refresh(row)
    return row


async def check_out(
    db: AsyncSession, current_user: CurrentUser, target_employee_id: uuid.UUID | None = None
) -> Attendance:
    employee_id = target_employee_id or current_user.employee_id
    if employee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No employee profile linked to this account")

    now = datetime.now(timezone.utc)
    today = now.astimezone(BUSINESS_TZ).date()
    row = await _get_today_row(db, employee_id, today)

    if row is None or row.check_in_time is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Must check in before checking out")
    if row.check_out_time is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked out today")

    row.check_out_time = now
    total_minutes = int((now - row.check_in_time).total_seconds() // 60)
    row.total_minutes = total_minutes
    if total_minutes < HALF_DAY_MINUTES:
        row.status = AttendanceStatus.HALF_DAY

    await record_audit_log(
        db, user_id=current_user.id, action="check_out", entity_type="attendance",
        entity_id=row.id, new_value={"check_out_time": now.isoformat(), "total_minutes": total_minutes},
    )
    await db.commit()
    await db.refresh(row)
    return row


async def get_attendance(db: AsyncSession, attendance_id: uuid.UUID) -> Attendance | None:
    result = await db.execute(select(Attendance).where(Attendance.id == attendance_id))
    return result.scalar_one_or_none()


async def update_attendance(
    db: AsyncSession, current_user: CurrentUser, row: Attendance, payload: AttendanceUpdate
) -> Attendance:
    """Admin/HR correction of a record (e.g. a missed check-out) — recomputes
    total_minutes whenever both times end up set, same rule as check_out."""
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(row, field) for field in changes}
    for field, value in changes.items():
        setattr(row, field, value)

    if row.check_in_time is not None and row.check_out_time is not None:
        row.total_minutes = int((row.check_out_time - row.check_in_time).total_seconds() // 60)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="attendance",
        entity_id=row.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(row)
    return row


async def get_today(db: AsyncSession, employee_id: uuid.UUID) -> Attendance | None:
    local_today = datetime.now(timezone.utc).astimezone(BUSINESS_TZ).date()
    return await _get_today_row(db, employee_id, local_today)


async def list_attendance(
    db: AsyncSession,
    current_user: CurrentUser,
    scope: Scope,
    *,
    employee_id: uuid.UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[Attendance]:
    query = select(Attendance)
    if scope == Scope.OWN:
        query = query.where(Attendance.employee_id == current_user.employee_id)
    elif scope == Scope.TEAM:
        query = query.join(Employee, Employee.id == Attendance.employee_id).where(
            (Employee.manager_id == current_user.employee_id) | (Employee.id == current_user.employee_id)
        )
        if employee_id is not None:
            query = query.where(Attendance.employee_id == employee_id)
    elif employee_id is not None:
        query = query.where(Attendance.employee_id == employee_id)
    if date_from is not None:
        query = query.where(Attendance.work_date >= date_from)
    if date_to is not None:
        query = query.where(Attendance.work_date <= date_to)
    result = await db.execute(query.order_by(Attendance.work_date.desc()))
    return list(result.scalars().all())
