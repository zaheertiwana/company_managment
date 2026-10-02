import uuid
from datetime import date, datetime, timezone

from sqlalchemy import and_, delete, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.enums import TaskStatus, UserRole
from app.models.project import Project
from app.models.task import Task
from app.models.task_assignee import TaskAssignee
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.audit import record_audit_log
from app.services.milestone_service import check_sequential_gate
from app.services.notification_service import notify_employee
from app.utils.serialization import jsonable_dict


def _assignee_exists_clause(employee_id: uuid.UUID):
    return exists().where(and_(TaskAssignee.task_id == Task.id, TaskAssignee.employee_id == employee_id))


async def _get_assignee_ids(db: AsyncSession, task_id: uuid.UUID) -> list[uuid.UUID]:
    result = await db.execute(select(TaskAssignee.employee_id).where(TaskAssignee.task_id == task_id))
    return [row[0] for row in result.all()]


async def _attach_assignee_ids(db: AsyncSession, tasks: list[Task]) -> list[Task]:
    if not tasks:
        return tasks
    task_ids = [t.id for t in tasks]
    result = await db.execute(
        select(TaskAssignee.task_id, TaskAssignee.employee_id).where(TaskAssignee.task_id.in_(task_ids))
    )
    by_task: dict[uuid.UUID, list[uuid.UUID]] = {}
    for task_id, employee_id in result.all():
        by_task.setdefault(task_id, []).append(employee_id)
    for t in tasks:
        t.assignee_ids = by_task.get(t.id, [])  # type: ignore[attr-defined]
    return tasks


async def _set_assignees(db: AsyncSession, task: Task, assignee_ids: list[uuid.UUID]) -> None:
    """Replace the task's full assignee set and keep the legacy assigned_to column
    (used by existing single-assignee notification/display code) synced to the first one."""
    await db.execute(delete(TaskAssignee).where(TaskAssignee.task_id == task.id))
    for employee_id in assignee_ids:
        db.add(TaskAssignee(task_id=task.id, employee_id=employee_id))
    task.assigned_to = assignee_ids[0] if assignee_ids else None
    await db.flush()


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
            query = query.where(or_(Task.assigned_to == employee_id, _assignee_exists_clause(employee_id)))
    elif scope == Scope.OWN:
        query = query.where(
            or_(
                Task.assigned_to == current_user.employee_id,
                _assignee_exists_clause(current_user.employee_id),
                Task.created_by == current_user.employee_id,
            )
        )
    elif employee_id is not None:
        query = query.where(or_(Task.assigned_to == employee_id, _assignee_exists_clause(employee_id)))

    result = await db.execute(query.order_by(Task.due_date.nulls_last(), Task.created_at.desc()))
    tasks = list(result.scalars().all())
    return await _attach_assignee_ids(db, tasks)


async def get_task(db: AsyncSession, task_id: uuid.UUID) -> Task | None:
    result = await db.execute(select(Task).where(Task.id == task_id, Task.deleted_at.is_(None)))
    task = result.scalar_one_or_none()
    if task is not None:
        task.assignee_ids = await _get_assignee_ids(db, task.id)  # type: ignore[attr-defined]
    return task


async def create_task(db: AsyncSession, current_user: CurrentUser, payload: TaskCreate) -> Task:
    data = payload.model_dump(exclude={"assignee_ids"})
    task = Task(**data, created_by=current_user.employee_id)
    db.add(task)
    await db.flush()

    assignee_ids = list(dict.fromkeys(payload.assignee_ids or []))
    if assignee_ids:
        await _set_assignees(db, task, assignee_ids)

    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="task",
        entity_id=task.id, new_value={"title": task.title, "project_id": str(task.project_id)},
    )
    for employee_id in assignee_ids:
        await notify_employee(
            db, employee_id, type="task_assigned", title="New task assigned",
            message=task.title, entity_type="task", entity_id=task.id,
        )
    await db.commit()
    await db.refresh(task)
    task.assignee_ids = assignee_ids  # type: ignore[attr-defined]
    return task


async def update_task(db: AsyncSession, current_user: CurrentUser, task: Task, payload: TaskUpdate) -> Task:
    changes = payload.model_dump(exclude_unset=True, exclude={"assignee_ids"})
    old_value = {field: getattr(task, field) for field in changes}

    for field, value in changes.items():
        setattr(task, field, value)

    if "status" in changes and task.status != TaskStatus.TODO and task.milestone_id is not None:
        await check_sequential_gate(db, task.project_id, task.milestone_id)

    if changes.get("status") == TaskStatus.COMPLETED and task.completed_date is None:
        task.completed_date = date.today()

    new_assignee_ids: list[uuid.UUID] | None = None
    if payload.assignee_ids is not None:
        previous_ids = set(await _get_assignee_ids(db, task.id))
        new_assignee_ids = list(dict.fromkeys(payload.assignee_ids))
        await _set_assignees(db, task, new_assignee_ids)
        for employee_id in new_assignee_ids:
            if employee_id not in previous_ids:
                await notify_employee(
                    db, employee_id, type="task_assigned", title="Task assigned to you",
                    message=task.title, entity_type="task", entity_id=task.id,
                )

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="task",
        entity_id=task.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(task)
    task.assignee_ids = (  # type: ignore[attr-defined]
        new_assignee_ids if new_assignee_ids is not None else await _get_assignee_ids(db, task.id)
    )
    return task


async def soft_delete_task(db: AsyncSession, current_user: CurrentUser, task: Task) -> None:
    task.deleted_at = datetime.now(timezone.utc)
    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="task",
        entity_id=task.id, new_value={"deleted_at": task.deleted_at.isoformat()},
    )
    await db.commit()
