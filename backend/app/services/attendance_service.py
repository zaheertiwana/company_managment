import uuid
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.config import settings
from app.models.attendance import Attendance
from app.models.employee import Employee
from app.models.enums import AttendanceStatus, EmploymentStatus, LeaveStatus, UserRole
from app.models.leave import LeaveRequest
from app.models.user import User
from app.schemas.attendance import AttendanceUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict

# Office shift is 10:00–17:00 local time (7 hours). 11:00 is still on time; late
# starts at 11:01. Arriving 3+ hours late marks the day HALF_DAY outright.
WORK_START_TIME = time(10, 0)
WORK_END_TIME = time(17, 0)
SHIFT_MINUTES = (WORK_END_TIME.hour * 60 + WORK_END_TIME.minute) - (
    WORK_START_TIME.hour * 60 + WORK_START_TIME.minute
)
LATE_THRESHOLD_MINUTES = 60
HALF_DAY_LATE_THRESHOLD_MINUTES = 180
# Check-in to check-out must cover at least this many minutes for a full day.
MIN_FULL_DAY_MINUTES = 5 * 60
# Monday=0 … Friday=4. Weekends are not attendance days.
WORKING_WEEKDAYS = frozenset({0, 1, 2, 3, 4})
# Only auto-mark the latest eligible working day. A long lookback used to
# recreate absences after intentional deletes (e.g. wiping old history).
ABSENCE_LOOKBACK_DAYS = 0
BUSINESS_TZ = ZoneInfo(settings.business_timezone)


def is_working_day(work_date: date) -> bool:
    return work_date.weekday() in WORKING_WEEKDAYS


def latest_absence_eligible_date(local_now: datetime | None = None) -> date:
    """Last weekday that should already be closed for attendance.

    Today is eligible only after the shift ends (17:00 local). Until then, people
    can still check in. Weekends are skipped.
    """
    now = local_now or datetime.now(timezone.utc).astimezone(BUSINESS_TZ)
    today = now.date()
    work_end_today = now.replace(
        hour=WORK_END_TIME.hour, minute=WORK_END_TIME.minute, second=0, microsecond=0
    )
    if is_working_day(today) and now >= work_end_today:
        return today
    candidate = today - timedelta(days=1)
    while not is_working_day(candidate):
        candidate -= timedelta(days=1)
    return candidate


def iter_working_days(start: date, end: date):
    day = start
    while day <= end:
        if is_working_day(day):
            yield day
        day += timedelta(days=1)


def _work_start_for(local_dt: datetime) -> datetime:
    return local_dt.replace(
        hour=WORK_START_TIME.hour, minute=WORK_START_TIME.minute, second=0, microsecond=0
    )


def minutes_late_for_checkin(check_in: datetime | None) -> int | None:
    """Minutes after official start (10:00). None when there is no check-in yet.
    Values at or below LATE_THRESHOLD_MINUTES are still considered on time."""
    if check_in is None:
        return None
    local = check_in.astimezone(BUSINESS_TZ) if check_in.tzinfo else check_in.replace(tzinfo=timezone.utc).astimezone(BUSINESS_TZ)
    return max(0, int((local - _work_start_for(local)).total_seconds() // 60))


def late_by_minutes_for_checkin(check_in: datetime | None) -> int | None:
    """Minutes after the late grace deadline (11:00). Null when on time or no check-in.

    Example: check-in at 11:15 → 15 (not 75 from 10:00).
    """
    minutes_after_start = minutes_late_for_checkin(check_in)
    if minutes_after_start is None or minutes_after_start <= LATE_THRESHOLD_MINUTES:
        return None
    return minutes_after_start - LATE_THRESHOLD_MINUTES


def _initial_status_for_checkin(local_check_in: datetime) -> AttendanceStatus:
    minutes_late = max(0, int((local_check_in - _work_start_for(local_check_in)).total_seconds() // 60))
    if minutes_late >= HALF_DAY_LATE_THRESHOLD_MINUTES:
        return AttendanceStatus.HALF_DAY
    # Strictly after the grace minute: 11:00 stays Present, 11:01 is Late.
    if minutes_late > LATE_THRESHOLD_MINUTES:
        return AttendanceStatus.LATE
    return AttendanceStatus.PRESENT


def _worked_full_day(total_minutes: int) -> bool:
    return total_minutes >= MIN_FULL_DAY_MINUTES


def skipped_minutes_for_shift(total_minutes: int | None) -> int | None:
    """How many minutes short of the full 7-hour shift. Null when unknown or complete."""
    if total_minutes is None:
        return None
    short = SHIFT_MINUTES - total_minutes
    return short if short > 0 else None


def status_after_checkout(checkin_status: AttendanceStatus, total_minutes: int) -> AttendanceStatus:
    """After checkout, hours decide half-day; arrival only decides late vs present.

    - Under 5 hours → HALF_DAY (even if check-in was after 1 PM)
    - 5+ hours and check-in after 11:00 (incl. after 1 PM) → LATE
    - 5+ hours and on-time check-in → PRESENT

    Check-in after 1 PM still shows HALF_DAY until checkout, then this recalculates.
    """
    if not _worked_full_day(total_minutes):
        return AttendanceStatus.HALF_DAY
    if checkin_status in (AttendanceStatus.LATE, AttendanceStatus.HALF_DAY):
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
    local_now = now.astimezone(BUSINESS_TZ)
    today = local_now.date()
    row = await _get_today_row(db, employee_id, today)

    if row is None or row.check_in_time is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Must check in before checking out")
    if row.check_out_time is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked out today")

    row.check_out_time = now
    total_minutes = int((now - row.check_in_time).total_seconds() // 60)
    row.total_minutes = total_minutes
    row.status = status_after_checkout(row.status, total_minutes)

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


def _recompute_total_minutes(row: Attendance) -> None:
    """Keep total_minutes in sync with check-in/out. Cleared when either time is missing."""
    if row.check_in_time is not None and row.check_out_time is not None:
        row.total_minutes = int((row.check_out_time - row.check_in_time).total_seconds() // 60)
    else:
        row.total_minutes = None


def _to_business_local(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc).astimezone(BUSINESS_TZ)
    return value.astimezone(BUSINESS_TZ)


def derive_attendance_status(
    check_in_time: datetime | None,
    check_out_time: datetime | None,
    total_minutes: int | None,
    *,
    preserve_leave: bool = False,
) -> AttendanceStatus:
    """Status from check-in/out times. Leave is kept only when there is no check-in."""
    if check_in_time is None:
        return AttendanceStatus.LEAVE if preserve_leave else AttendanceStatus.ABSENT

    checkin_status = _initial_status_for_checkin(_to_business_local(check_in_time))
    if check_out_time is None or total_minutes is None:
        return checkin_status
    return status_after_checkout(checkin_status, total_minutes)


def recompute_attendance_derived_fields(row: Attendance) -> None:
    """Refresh total_minutes and status from the stored check-in/out times."""
    preserve_leave = row.status == AttendanceStatus.LEAVE and row.check_in_time is None
    _recompute_total_minutes(row)
    row.status = derive_attendance_status(
        row.check_in_time,
        row.check_out_time,
        row.total_minutes,
        preserve_leave=preserve_leave,
    )


async def update_attendance(
    db: AsyncSession, current_user: CurrentUser, row: Attendance, payload: AttendanceUpdate
) -> Attendance:
    """Admin/HR correction — total and status follow check-in/out times."""
    changes = payload.model_dump(exclude_unset=True)
    # Status is derived from times; only LEAVE may be kept when there is no check-in.
    requested_status = changes.pop("status", None)
    old_value = {field: getattr(row, field) for field in changes}
    for field, value in changes.items():
        setattr(row, field, value)

    if row.check_in_time is None and (
        requested_status == AttendanceStatus.LEAVE or row.status == AttendanceStatus.LEAVE
    ):
        row.status = AttendanceStatus.LEAVE
        _recompute_total_minutes(row)
    else:
        recompute_attendance_derived_fields(row)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="attendance",
        entity_id=row.id, old_value=jsonable_dict(old_value),
        new_value=jsonable_dict(
            {**changes, "total_minutes": row.total_minutes, "status": row.status.value}
        ),
    )
    await db.commit()
    await db.refresh(row)
    return row


async def get_today(db: AsyncSession, employee_id: uuid.UUID) -> Attendance | None:
    await ensure_weekday_absences(db)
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
    await ensure_weekday_absences(db)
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


async def ensure_weekday_absences(db: AsyncSession, *, lookback_days: int = ABSENCE_LOOKBACK_DAYS) -> int:
    """Create ABSENT rows for active staff who never checked in on Mon–Fri.

    By default only the latest eligible working day is filled (after shift end).
    Skips weekends, admins, inactive/deleted staff, people on approved leave, and
    any date that already has an attendance row. Returns how many rows were added.
    """
    local_now = datetime.now(timezone.utc).astimezone(BUSINESS_TZ)
    end = latest_absence_eligible_date(local_now)
    start = end - timedelta(days=max(lookback_days, 0))
    working_days = list(iter_working_days(start, end))
    if not working_days:
        return 0

    employees_result = await db.execute(
        select(Employee.id, Employee.joining_date, Employee.created_at)
        .join(User, User.id == Employee.user_id)
        .where(
            Employee.deleted_at.is_(None),
            Employee.employment_status == EmploymentStatus.ACTIVE,
            User.deleted_at.is_(None),
            User.is_active.is_(True),
            User.is_super_admin.is_(False),
            User.role != UserRole.ADMIN,
        )
    )
    employees = list(employees_result.all())
    if not employees:
        return 0

    employee_ids = [row.id for row in employees]
    existing_result = await db.execute(
        select(Attendance.employee_id, Attendance.work_date).where(
            Attendance.employee_id.in_(employee_ids),
            Attendance.work_date.in_(working_days),
        )
    )
    existing = {(emp_id, work_date) for emp_id, work_date in existing_result.all()}

    leave_result = await db.execute(
        select(LeaveRequest.employee_id, LeaveRequest.start_date, LeaveRequest.end_date).where(
            LeaveRequest.employee_id.in_(employee_ids),
            LeaveRequest.status == LeaveStatus.APPROVED,
            LeaveRequest.start_date <= end,
            LeaveRequest.end_date >= start,
        )
    )
    on_leave: set[tuple[uuid.UUID, date]] = set()
    for emp_id, leave_start, leave_end in leave_result.all():
        for work_date in working_days:
            if leave_start <= work_date <= leave_end:
                on_leave.add((emp_id, work_date))

    created = 0
    for emp_id, joining_date, created_at in employees:
        # Never invent absences before the person joined / was created.
        if joining_date is not None:
            earliest = joining_date
        elif created_at.tzinfo is None:
            earliest = created_at.date()
        else:
            earliest = created_at.astimezone(BUSINESS_TZ).date()
        for work_date in working_days:
            if work_date < earliest:
                continue
            key = (emp_id, work_date)
            if key in existing or key in on_leave:
                continue
            db.add(
                Attendance(
                    employee_id=emp_id,
                    work_date=work_date,
                    status=AttendanceStatus.ABSENT,
                    notes="Auto-marked absent (no check-in on a working day)",
                )
            )
            existing.add(key)
            created += 1

    if created:
        await db.commit()
    return created
