import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.daily_work import DailyWorkCreate, DailyWorkEdit, DailyWorkOut
from app.services import daily_work_service

router = APIRouter(prefix="/api/daily-work", tags=["daily-work"])


@router.get("", response_model=list[DailyWorkOut])
async def list_daily_work(
    employee_id: uuid.UUID | None = Query(default=None),
    project_id: uuid.UUID | None = Query(default=None),
    task_id: uuid.UUID | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("daily_work", "read")),
) -> list[DailyWorkOut]:
    return await daily_work_service.list_daily_work(
        db, current_user, scope,
        employee_id=employee_id, project_id=project_id, task_id=task_id, date_from=date_from, date_to=date_to,
    )


@router.post("", response_model=DailyWorkOut, status_code=status.HTTP_201_CREATED)
async def create_daily_work(
    payload: DailyWorkCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("daily_work", "write")),
) -> DailyWorkOut:
    if payload.employee_id is not None and payload.employee_id != current_user.employee_id:
        if scope != Scope.ALL:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to log work on behalf of another employee")
        target = payload.employee_id
    else:
        target = current_user.employee_id
    return await daily_work_service.create_daily_work(db, current_user, payload, target)


@router.put("/{entry_id}", response_model=DailyWorkOut)
async def update_daily_work(
    entry_id: uuid.UUID,
    payload: DailyWorkEdit,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("daily_work", "write")),
) -> DailyWorkOut:
    entry = await daily_work_service.get_daily_work(db, entry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Daily work entry not found")
    if scope == Scope.OWN and entry.employee_id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to edit this entry")
    return await daily_work_service.update_daily_work(db, current_user, entry, payload)
