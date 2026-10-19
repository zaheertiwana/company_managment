import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.models.enums import UserRole
from app.schemas.attendance import AttendanceOut, AttendanceUpdate
from app.services import attendance_service

router = APIRouter(prefix="/api/attendance", tags=["attendance"])


def _resolve_target(current_user: CurrentUser, scope: Scope, employee_id: uuid.UUID | None) -> uuid.UUID | None:
    """OWN-scope callers may only ever act on themselves; ALL-scope may
    target any employee_id, defaulting to themselves when none is given."""
    if employee_id is None or scope == Scope.OWN:
        return current_user.employee_id
    if scope != Scope.ALL:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to act on behalf of another employee")
    return employee_id


def _assert_can_check_in_out(current_user: CurrentUser) -> None:
    if current_user.role == UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admins cannot mark attendance")


@router.get("", response_model=list[AttendanceOut])
async def list_attendance(
    employee_id: uuid.UUID | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("attendance", "read")),
) -> list[AttendanceOut]:
    return await attendance_service.list_attendance(
        db, current_user, scope, employee_id=employee_id, date_from=date_from, date_to=date_to
    )


@router.get("/today", response_model=AttendanceOut | None)
async def get_today(
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("attendance", "read")),
) -> AttendanceOut | None:
    target = _resolve_target(current_user, scope, employee_id)
    if target is None:
        return None
    return await attendance_service.get_today(db, target)


@router.post("/check-in", response_model=AttendanceOut)
async def check_in(
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("attendance", "write")),
) -> AttendanceOut:
    _assert_can_check_in_out(current_user)
    target = _resolve_target(current_user, scope, employee_id)
    return await attendance_service.check_in(db, current_user, target)


@router.post("/check-out", response_model=AttendanceOut)
async def check_out(
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("attendance", "write")),
) -> AttendanceOut:
    _assert_can_check_in_out(current_user)
    target = _resolve_target(current_user, scope, employee_id)
    return await attendance_service.check_out(db, current_user, target)


@router.put("/{attendance_id}", response_model=AttendanceOut)
async def update_attendance(
    attendance_id: uuid.UUID,
    payload: AttendanceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("attendance", "write")),
) -> AttendanceOut:
    # Correcting a record (times/status/notes) is an ADMIN/HR action, distinct from
    # the EMPLOYEE/INTERN self-service Scope.OWN granted for check-in/check-out above.
    if scope != Scope.ALL:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to edit attendance records")
    row = await attendance_service.get_attendance(db, attendance_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attendance record not found")
    return await attendance_service.update_attendance(db, current_user, row, payload)
