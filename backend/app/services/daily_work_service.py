import uuid
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.daily_work import DailyWorkUpdate
from app.models.employee import Employee
from app.models.task import Task
from app.schemas.daily_work import DailyWorkCreate, DailyWorkEdit
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict


async def list_daily_work(
    db: AsyncSession,
    current_user: CurrentUser,
    scope: Scope,
    *,
    employee_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
    task_id: uuid.UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[DailyWorkUpdate]:
    query = select(DailyWorkUpdate)
    if scope == Scope.OWN:
        query = query.where(DailyWorkUpdate.employee_id == current_user.employee_id)
    elif scope == Scope.TEAM:
        query = query.join(Employee, Employee.id == DailyWorkUpdate.employee_id).where(
            (Employee.manager_id == current_user.employee_id) | (Employee.id == current_user.employee_id)
        )
        if employee_id is not None:
            query = query.where(DailyWorkUpdate.employee_id == employee_id)
    elif employee_id is not None:
        query = query.where(DailyWorkUpdate.employee_id == employee_id)

    if project_id is not None:
        query = query.where(DailyWorkUpdate.project_id == project_id)
    if task_id is not None:
        query = query.where(DailyWorkUpdate.task_id == task_id)
    if date_from is not None:
        query = query.where(DailyWorkUpdate.work_date >= date_from)
    if date_to is not None:
        query = query.where(DailyWorkUpdate.work_date <= date_to)

    result = await db.execute(query.order_by(DailyWorkUpdate.work_date.desc(), DailyWorkUpdate.created_at.desc()))
    return list(result.scalars().all())


async def get_daily_work(db: AsyncSession, entry_id: uuid.UUID) -> DailyWorkUpdate | None:
    result = await db.execute(select(DailyWorkUpdate).where(DailyWorkUpdate.id == entry_id))
    return result.scalar_one_or_none()


async def update_daily_work(
    db: AsyncSession, current_user: CurrentUser, entry: DailyWorkUpdate, payload: DailyWorkEdit
) -> DailyWorkUpdate:
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(entry, field) for field in changes}
    for field, value in changes.items():
        setattr(entry, field, value)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="daily_work_update",
        entity_id=entry.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(entry)
    return entry


async def create_daily_work(
    db: AsyncSession,
    current_user: CurrentUser,
    payload: DailyWorkCreate,
    target_employee_id: uuid.UUID | None = None,
) -> DailyWorkUpdate:
    employee_id = target_employee_id or current_user.employee_id
    if employee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No employee profile linked to this account")

    if payload.task_id is not None:
        task_result = await db.execute(select(Task).where(Task.id == payload.task_id))
        task = task_result.scalar_one_or_none()
        if task is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
        if payload.project_id is not None and task.project_id != payload.project_id:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Task does not belong to the given project")

    entry = DailyWorkUpdate(employee_id=employee_id, **payload.model_dump(exclude={"employee_id"}))
    db.add(entry)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="daily_work_update",
        entity_id=entry.id,
        new_value={
            "work_date": entry.work_date.isoformat(),
            "description": entry.description,
        },
    )
    await db.commit()
    await db.refresh(entry)
    return entry
