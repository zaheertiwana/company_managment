import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission, resolve_scope
from app.database import get_db
from app.models.enums import UserRole
from app.models.project import ProjectMember
from app.models.task import Task
from app.models.task_assignee import TaskAssignee
from app.schemas.milestone import MilestoneCreate, MilestoneOut, MilestoneUpdate
from app.services import milestone_service, project_service

router = APIRouter(prefix="/api/milestones", tags=["milestones"])


async def _is_involved_in_project(db: AsyncSession, project_id: uuid.UUID, employee_id: uuid.UUID | None) -> bool:
    if employee_id is None:
        return False
    member_result = await db.execute(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project_id,
            ProjectMember.employee_id == employee_id,
            ProjectMember.left_at.is_(None),
        )
    )
    if member_result.scalar_one_or_none() is not None:
        return True
    task_result = await db.execute(
        select(Task.id)
        .where(
            Task.project_id == project_id,
            Task.deleted_at.is_(None),
            or_(
                Task.assigned_to == employee_id,
                Task.created_by == employee_id,
                exists().where(and_(TaskAssignee.task_id == Task.id, TaskAssignee.employee_id == employee_id)),
            ),
        )
        .limit(1)
    )
    return task_result.scalar_one_or_none() is not None


async def _check_read_access(db: AsyncSession, current_user: CurrentUser, scope: Scope, project_id: uuid.UUID) -> None:
    if scope == Scope.ALL:
        return
    if current_user.role == UserRole.MANAGER:
        project = await project_service.get_project(db, project_id)
        if project is not None and project.manager_id == current_user.employee_id:
            return
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view milestones for this project")
    if await _is_involved_in_project(db, project_id, current_user.employee_id):
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view milestones for this project")


async def _check_write_access(db: AsyncSession, current_user: CurrentUser, project_id: uuid.UUID) -> None:
    write_scope = resolve_scope(current_user.role, "milestones", "write")
    if write_scope == Scope.NONE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to manage milestones for this project")
    if write_scope == Scope.OWN:
        project = await project_service.get_project(db, project_id)
        if project is None or project.manager_id != current_user.employee_id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to manage milestones for this project")


@router.get("", response_model=list[MilestoneOut])
async def list_milestones(
    project_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("milestones", "read")),
) -> list[MilestoneOut]:
    await _check_read_access(db, current_user, scope, project_id)
    return await milestone_service.list_milestones(db, project_id)


@router.post("", response_model=MilestoneOut, status_code=status.HTTP_201_CREATED)
async def create_milestone(
    payload: MilestoneCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> MilestoneOut:
    await _check_write_access(db, current_user, payload.project_id)
    if current_user.employee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No employee profile linked to this account")
    return await milestone_service.create_milestone(db, current_user, payload)


@router.put("/{milestone_id}", response_model=MilestoneOut)
async def update_milestone(
    milestone_id: uuid.UUID,
    payload: MilestoneUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> MilestoneOut:
    milestone = await milestone_service.get_milestone(db, milestone_id)
    if milestone is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Milestone not found")
    await _check_write_access(db, current_user, milestone.project_id)
    return await milestone_service.update_milestone(db, current_user, milestone, payload)


@router.delete("/{milestone_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_milestone(
    milestone_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> None:
    milestone = await milestone_service.get_milestone(db, milestone_id)
    if milestone is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Milestone not found")
    await _check_write_access(db, current_user, milestone.project_id)
    await milestone_service.delete_milestone(db, current_user, milestone)
