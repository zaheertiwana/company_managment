import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.daily_work import DailyWorkUpdate
from app.models.enums import TaskStatus
from app.models.project import Project, ProjectMember, ProjectService
from app.models.task import Task
from app.models.timeline import ProjectTimeline
from app.schemas.project import ProjectCreate, ProjectMemberCreate, ProjectUpdate
from app.services.audit import record_audit_log
from app.services.notification_service import notify_employee
from app.utils.serialization import jsonable_dict


async def list_projects(db: AsyncSession, current_user: CurrentUser, scope: Scope) -> list[Project]:
    query = select(Project).where(Project.deleted_at.is_(None))
    if scope == Scope.OWN:
        query = query.outerjoin(ProjectMember, ProjectMember.project_id == Project.id).where(
            (Project.manager_id == current_user.employee_id)
            | (ProjectMember.employee_id == current_user.employee_id)
        )
    result = await db.execute(query.order_by(Project.created_at.desc()).distinct())
    return list(result.scalars().all())


async def list_projects_for_employee(db: AsyncSession, employee_id: uuid.UUID) -> list[Project]:
    """Projects the employee is a member of, or manages."""
    query = (
        select(Project)
        .outerjoin(ProjectMember, ProjectMember.project_id == Project.id)
        .where(
            Project.deleted_at.is_(None),
            (ProjectMember.employee_id == employee_id) | (Project.manager_id == employee_id),
        )
        .order_by(Project.created_at.desc())
        .distinct()
    )
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_project(db: AsyncSession, project_id: uuid.UUID) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.deleted_at.is_(None))
    )
    return result.scalar_one_or_none()


async def _add_timeline_event(
    db: AsyncSession, project_id: uuid.UUID, event_type: str, title: str,
    description: str | None, created_by: uuid.UUID | None,
) -> None:
    db.add(ProjectTimeline(
        project_id=project_id, event_type=event_type, title=title, description=description,
        event_date=datetime.now(timezone.utc), created_by=created_by,
    ))


async def create_project(db: AsyncSession, current_user: CurrentUser, payload: ProjectCreate) -> Project:
    project = Project(**payload.model_dump())
    db.add(project)
    await db.flush()

    await _add_timeline_event(
        db, project.id, "created", "Project created",
        f"Status: {project.status.value}", current_user.employee_id,
    )
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="project",
        entity_id=project.id, new_value={"name": project.name, "status": project.status.value},
    )
    await db.commit()
    await db.refresh(project)
    return project


async def update_project(
    db: AsyncSession, current_user: CurrentUser, project: Project, payload: ProjectUpdate
) -> Project:
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(project, field) for field in changes}

    old_status = project.status
    for field, value in changes.items():
        setattr(project, field, value)

    if "status" in changes and changes["status"] != old_status:
        await _add_timeline_event(
            db, project.id, "status_change",
            f"Status changed: {old_status.value} -> {project.status.value}",
            None, current_user.employee_id,
        )

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="project",
        entity_id=project.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(project)
    return project


async def soft_delete_project(db: AsyncSession, current_user: CurrentUser, project: Project) -> None:
    project.deleted_at = datetime.now(timezone.utc)
    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="project",
        entity_id=project.id, new_value={"deleted_at": project.deleted_at.isoformat()},
    )
    await db.commit()


async def list_members(db: AsyncSession, project_id: uuid.UUID) -> list[ProjectMember]:
    result = await db.execute(
        select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.left_at.is_(None))
    )
    return list(result.scalars().all())


async def add_member(
    db: AsyncSession, current_user: CurrentUser, project: Project, payload: ProjectMemberCreate
) -> ProjectMember:
    member = ProjectMember(
        project_id=project.id, employee_id=payload.employee_id,
        role_on_project=payload.role_on_project, joined_at=datetime.now(timezone.utc),
    )
    db.add(member)
    await db.flush()
    await _add_timeline_event(
        db, project.id, "member_added", "Team member added",
        payload.role_on_project, current_user.employee_id,
    )
    await record_audit_log(
        db, user_id=current_user.id, action="add_member", entity_type="project",
        entity_id=project.id, new_value={"employee_id": str(payload.employee_id)},
    )
    await notify_employee(
        db, payload.employee_id, type="project_assignment", title="Added to a project",
        message=f"You were added to {project.name}", entity_type="project", entity_id=project.id,
    )
    await db.commit()
    await db.refresh(member)
    return member


async def remove_member(db: AsyncSession, current_user: CurrentUser, project: Project, member: ProjectMember) -> None:
    member.left_at = datetime.now(timezone.utc)
    await _add_timeline_event(
        db, project.id, "member_removed", "Team member removed", None, current_user.employee_id,
    )
    await record_audit_log(
        db, user_id=current_user.id, action="remove_member", entity_type="project",
        entity_id=project.id, new_value={"employee_id": str(member.employee_id)},
    )
    await db.commit()


async def link_service(db: AsyncSession, project: Project, service_id: uuid.UUID) -> None:
    existing = await db.execute(
        select(ProjectService).where(
            ProjectService.project_id == project.id, ProjectService.service_id == service_id
        )
    )
    if existing.scalar_one_or_none() is None:
        db.add(ProjectService(project_id=project.id, service_id=service_id))
        await db.commit()


async def unlink_service(db: AsyncSession, project: Project, service_id: uuid.UUID) -> None:
    existing = await db.execute(
        select(ProjectService).where(
            ProjectService.project_id == project.id, ProjectService.service_id == service_id
        )
    )
    link = existing.scalar_one_or_none()
    if link is not None:
        await db.delete(link)
        await db.commit()


async def get_timeline(db: AsyncSession, project_id: uuid.UUID) -> list[ProjectTimeline]:
    result = await db.execute(
        select(ProjectTimeline)
        .where(ProjectTimeline.project_id == project_id)
        .order_by(ProjectTimeline.event_date)
    )
    return list(result.scalars().all())


async def get_project_history(db: AsyncSession, project: Project) -> dict:
    members = await list_members(db, project.id)

    service_ids_result = await db.execute(
        select(ProjectService.service_id).where(ProjectService.project_id == project.id)
    )
    service_ids = list(service_ids_result.scalars().all())

    task_counts = await db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.project_id == project.id, Task.deleted_at.is_(None))
        .group_by(Task.status)
    )
    counts = {status: count for status, count in task_counts.all()}
    task_count = sum(counts.values())
    completed = counts.get(TaskStatus.COMPLETED, 0)
    cancelled = counts.get(TaskStatus.CANCELLED, 0)

    hours_result = await db.execute(
        select(func.coalesce(func.sum(DailyWorkUpdate.hours_worked), 0)).where(
            DailyWorkUpdate.project_id == project.id
        )
    )
    total_hours = float(hours_result.scalar_one())

    timeline = await get_timeline(db, project.id)

    from app.services.milestone_service import project_progress_percentage

    project.progress_percentage = await project_progress_percentage(db, project.id)  # type: ignore[attr-defined]

    return {
        "project": project,
        "members": members,
        "service_ids": service_ids,
        "task_count": task_count,
        "completed_task_count": completed,
        "cancelled_task_count": cancelled,
        "total_hours_logged": total_hours,
        "timeline": timeline,
    }
