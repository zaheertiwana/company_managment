import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.leave import LeaveRequestCreate, LeaveRequestEdit, LeaveRequestOut, LeaveReviewDecision
from app.services import leave_service

router = APIRouter(prefix="/api/leave-requests", tags=["leave-requests"])


@router.get("", response_model=list[LeaveRequestOut])
async def list_leave_requests(
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("leave_requests", "read")),
) -> list[LeaveRequestOut]:
    return await leave_service.list_leave_requests(db, current_user, scope, employee_id)


@router.post("", response_model=LeaveRequestOut, status_code=status.HTTP_201_CREATED)
async def create_leave_request(
    payload: LeaveRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("leave_requests", "write")),
) -> LeaveRequestOut:
    return await leave_service.create_leave_request(db, current_user, payload)


@router.put("/{leave_id}", response_model=LeaveRequestOut)
async def update_leave_request(
    leave_id: uuid.UUID,
    payload: LeaveRequestEdit,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> LeaveRequestOut:
    # Self-only, same as cancel below — editing on an employee's behalf is a
    # separate policy question, not enabled here.
    leave = await leave_service.get_leave_request(db, leave_id)
    if leave is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave request not found")
    return await leave_service.update_leave_request(db, current_user, leave, payload)


@router.put("/{leave_id}/review", response_model=LeaveRequestOut)
async def review_leave_request(
    leave_id: uuid.UUID,
    payload: LeaveReviewDecision,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("leave_requests", "review")),
) -> LeaveRequestOut:
    leave = await leave_service.get_leave_request(db, leave_id)
    if leave is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave request not found")
    return await leave_service.review_leave_request(db, current_user, leave, payload.approve)


@router.put("/{leave_id}/cancel", response_model=LeaveRequestOut)
async def cancel_leave_request(
    leave_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> LeaveRequestOut:
    leave = await leave_service.get_leave_request(db, leave_id)
    if leave is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave request not found")
    return await leave_service.cancel_leave_request(db, current_user, leave)
