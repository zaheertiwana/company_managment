import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.employee import Employee
from app.models.enums import LeaveStatus, UserRole
from app.models.leave import LeaveRequest
from app.models.user import User
from app.schemas.leave import LeaveRequestCreate, LeaveRequestEdit
from app.utils.serialization import jsonable_dict
from app.services.audit import record_audit_log
from app.services.notification_service import notify_employee


async def _notify_admins_and_hr(db: AsyncSession, leave: LeaveRequest, requester_name: str) -> None:
    result = await db.execute(
        select(Employee.id).join(User, User.id == Employee.user_id).where(
            User.role.in_([UserRole.ADMIN, UserRole.HR]), User.is_active.is_(True)
        )
    )
    for (reviewer_employee_id,) in result.all():
        await notify_employee(
            db, reviewer_employee_id,
            type="leave_requested",
            title="New leave request",
            message=f"{requester_name} requested {leave.leave_type.value.lower()} leave "
                     f"({leave.start_date.isoformat()} – {leave.end_date.isoformat()}).",
            entity_type="leave_request", entity_id=leave.id,
        )


async def list_leave_requests(
    db: AsyncSession, current_user: CurrentUser, scope: Scope, employee_id: uuid.UUID | None = None
) -> list[LeaveRequest]:
    query = select(LeaveRequest)
    if scope == Scope.OWN:
        query = query.where(LeaveRequest.employee_id == current_user.employee_id)
    elif scope == Scope.TEAM:
        query = query.join(Employee, Employee.id == LeaveRequest.employee_id).where(
            (Employee.manager_id == current_user.employee_id) | (Employee.id == current_user.employee_id)
        )
        if employee_id is not None:
            query = query.where(LeaveRequest.employee_id == employee_id)
    elif employee_id is not None:
        query = query.where(LeaveRequest.employee_id == employee_id)

    result = await db.execute(query.order_by(LeaveRequest.created_at.desc()))
    return list(result.scalars().all())


async def create_leave_request(
    db: AsyncSession, current_user: CurrentUser, payload: LeaveRequestCreate
) -> LeaveRequest:
    if current_user.employee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No employee profile linked to this account")
    if payload.end_date < payload.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "end_date must be on or after start_date")

    leave = LeaveRequest(employee_id=current_user.employee_id, **payload.model_dump())
    db.add(leave)
    await db.flush()

    name_result = await db.execute(select(Employee.full_name).where(Employee.id == current_user.employee_id))
    requester_name = name_result.scalar_one_or_none() or current_user.email
    await _notify_admins_and_hr(db, leave, requester_name)

    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="leave_request",
        entity_id=leave.id, new_value={"leave_type": leave.leave_type.value, "status": leave.status.value},
    )
    await db.commit()
    await db.refresh(leave)
    return leave


async def get_leave_request(db: AsyncSession, leave_id: uuid.UUID) -> LeaveRequest | None:
    result = await db.execute(select(LeaveRequest).where(LeaveRequest.id == leave_id))
    return result.scalar_one_or_none()


async def update_leave_request(
    db: AsyncSession, current_user: CurrentUser, leave: LeaveRequest, payload: LeaveRequestEdit
) -> LeaveRequest:
    if leave.employee_id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only edit your own leave requests")
    if leave.status != LeaveStatus.PENDING:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only pending leave requests can be edited")

    changes = payload.model_dump(exclude_unset=True)
    new_start = changes.get("start_date", leave.start_date)
    new_end = changes.get("end_date", leave.end_date)
    if new_end < new_start:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "end_date must be on or after start_date")

    old_value = {field: getattr(leave, field) for field in changes}
    for field, value in changes.items():
        setattr(leave, field, value)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="leave_request",
        entity_id=leave.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(leave)
    return leave


async def review_leave_request(
    db: AsyncSession, current_user: CurrentUser, leave: LeaveRequest, approve: bool
) -> LeaveRequest:
    if leave.status != LeaveStatus.PENDING:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only pending leave requests can be reviewed")

    old_status = leave.status
    leave.status = LeaveStatus.APPROVED if approve else LeaveStatus.REJECTED
    leave.reviewed_by = current_user.employee_id
    leave.reviewed_at = datetime.now(timezone.utc)

    await notify_employee(
        db, leave.employee_id,
        type="leave_reviewed",
        title=f"Leave request {leave.status.value.lower()}",
        message=f"Your {leave.leave_type.value.lower()} leave request was {leave.status.value.lower()}.",
        entity_type="leave_request", entity_id=leave.id,
    )
    await record_audit_log(
        db, user_id=current_user.id, action="review", entity_type="leave_request",
        entity_id=leave.id, old_value={"status": old_status.value}, new_value={"status": leave.status.value},
    )
    await db.commit()
    await db.refresh(leave)
    return leave


async def cancel_leave_request(db: AsyncSession, current_user: CurrentUser, leave: LeaveRequest) -> LeaveRequest:
    if leave.employee_id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only cancel your own leave requests")
    if leave.status != LeaveStatus.PENDING:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only pending leave requests can be cancelled")

    leave.status = LeaveStatus.CANCELLED
    await record_audit_log(
        db, user_id=current_user.id, action="cancel", entity_type="leave_request",
        entity_id=leave.id, new_value={"status": leave.status.value},
    )
    await db.commit()
    await db.refresh(leave)
    return leave
