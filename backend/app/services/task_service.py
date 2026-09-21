import uuid
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.enums import TaskStatus, UserRole
from app.models.project import Project
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.audit import record_audit_log
from app.services.notification_service import notify_employee
from app.utils.serialization import jsonable_dict


async def list_tasks(
    db: AsyncSession,
    current_user: CurrentUser,
    scope: Scope,
    project_id: uuid.UUID | None = None,
    employee_id: uuid.UUID | None = None,
) -> list[Task]:
    query = select(Task).where(Task.deleted_at.is_(None))
    if project_id:
        query = query.where(Task.project_id == project_id)

    if scope == Scope.OWN and current_user.role == UserRole.MANAGER:
        # "Own" for a manager means tasks within projects they manage, not tasks assigned to them.
        query = query.join(Project, Project.id == Task.project_id).where(
            Project.manager_id == current_user.employee_id
        )
        if employee_id is not None:
            query = query.where(Task.assigned_to == employee_id)
    elif scope == Scope.OWN:
        query = query.where(
            (Task.assigned_to == current_user.employee_id) | (Task.created_by == current_user.employee_id)
        )
    elif employee_id is not None:
        query = query.where(Task.assigned_to == employee_id)

    result = await db.execute(query.order_by(Task.due_date.nulls_last(), Task.created_at.desc()))
    return list(result.scalars().all())


async def get_task(db: AsyncSession, task_id: uuid.UUID) -> Task | None:
    result = await db.execute(select(Task).where(Task.id == task_id, Task.deleted_at.is_(None)))
    return result.scalar_one_or_none()


async def create_task(db: AsyncSession, current_user: CurrentUser, payload: TaskCreate) -> Task:
    task = Task(**payload.model_dump(), created_by=current_user.employee_id)
    db.add(task)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="task",
        entity_id=task.id, new_value={"title": task.title, "project_id": str(task.project_id)},
    )
    if task.assigned_to is not None:
        await notify_employee(
            db, task.assigned_to, type="task_assigned", title="New task assigned",
            message=task.title, entity_type="task", entity_id=task.id,
        )
    await db.commit()
    await db.refresh(task)
    return task


async def update_task(db: AsyncSession, current_user: CurrentUser, task: Task, payload: TaskUpdate) -> Task:
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(task, field) for field in changes}
    reassigned = "assigned_to" in changes and changes["assigned_to"] != old_value.get("assigned_to")

    for field, value in changes.items():
        setattr(task, field, value)

    if changes.get("status") == TaskStatus.COMPLETED and task.completed_date is None:
        task.completed_date = date.today()

    if reassigned and task.assigned_to is not None:
        await notify_employee(
            db, task.assigned_to, type="task_assigned", title="Task assigned to you",
            message=task.title, entity_type="task", entity_id=task.id,
        )

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="task",
        entity_id=task.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(task)
    return task


async def soft_delete_task(db: AsyncSession, current_user: CurrentUser, task: Task) -> None:
    task.deleted_at = datetime.now(timezone.utc)
    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="task",
        entity_id=task.id, new_value={"deleted_at": task.deleted_at.isoformat()},
    )
    await db.commit()
