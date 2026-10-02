import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission, resolve_scope
from app.database import get_db
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services import project_service, task_service

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
async def list_tasks(
    project_id: uuid.UUID | None = Query(default=None),
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("tasks", "read")),
) -> list[TaskOut]:
    return await task_service.list_tasks(db, current_user, scope, project_id, employee_id)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("tasks", "write")),
) -> TaskOut:
    return await task_service.create_task(db, current_user, payload)


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("tasks", "read")),
) -> TaskOut:
    task = await task_service.get_task(db, task_id)
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    is_assignee = current_user.employee_id is not None and current_user.employee_id in task.assignee_ids
    if scope == Scope.OWN and not is_assignee and task.created_by != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this task")
    return task


@router.put("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> TaskOut:
    task = await task_service.get_task(db, task_id)
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")

    write_scope = resolve_scope(current_user.role, "tasks", "write")
    if write_scope != Scope.NONE:
        if write_scope == Scope.OWN:
            project = await project_service.get_project(db, task.project_id)
            if project is None or project.manager_id != current_user.employee_id:
                raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to update this task")
        return await task_service.update_task(db, current_user, task, payload)

    own_status_scope = resolve_scope(current_user.role, "tasks", "update_own_status")
    is_assignee = current_user.employee_id is not None and current_user.employee_id in task.assignee_ids
    if own_status_scope != Scope.NONE and is_assignee:
        # Employees/interns may only move their own assigned task's status and log actual hours.
        restricted = TaskUpdate(status=payload.status, actual_hours=payload.actual_hours)
        return await task_service.update_task(db, current_user, task, restricted)

    raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to update this task")


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("tasks", "write")),
) -> None:
    task = await task_service.get_task(db, task_id)
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    if scope == Scope.OWN:
        project = await project_service.get_project(db, task.project_id)
        if project is None or project.manager_id != current_user.employee_id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to delete this task")
    await task_service.soft_delete_task(db, current_user, task)
