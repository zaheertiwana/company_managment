import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.attendance import AttendanceOut
from app.services import attendance_service

router = APIRouter(prefix="/api/attendance", tags=["attendance"])


def _resolve_target(current_user: CurrentUser, scope: Scope, employee_id: uuid.UUID | None) -> uuid.UUID | None:
    """OWN-scope callers may only ever act on themselves; ALL-scope (admin/HR) may
    target any employee_id, defaulting to themselves when none is given."""
    if employee_id is None or scope == Scope.OWN:
        return current_user.employee_id
    if scope != Scope.ALL:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to act on behalf of another employee")
    return employee_id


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
    target = _resolve_target(current_user, scope, employee_id)
    return await attendance_service.check_in(db, current_user, target)


@router.post("/check-out", response_model=AttendanceOut)
async def check_out(
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("attendance", "write")),
) -> AttendanceOut:
    target = _resolve_target(current_user, scope, employee_id)
    return await attendance_service.check_out(db, current_user, target)
