import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.models.enums import UserRole
from app.schemas.project import (
    ProjectCreate,
    ProjectHistoryOut,
    ProjectMemberCreate,
    ProjectMemberOut,
    ProjectOut,
    ProjectServiceLink,
    ProjectTimelineOut,
    ProjectUpdate,
)
from app.services import milestone_service, project_service

router = APIRouter(prefix="/api/projects", tags=["projects"])


async def _with_progress(db: AsyncSession, project) -> ProjectOut:
    progress = await milestone_service.project_progress_percentage(db, project.id)
    project.progress_percentage = progress  # type: ignore[attr-defined]
    return project


async def _with_progress_many(db: AsyncSession, projects: list) -> list:
    progress_map = await milestone_service.progress_for_projects(db, [p.id for p in projects])
    for project in projects:
        project.progress_percentage = progress_map.get(project.id, 0)  # type: ignore[attr-defined]
    return projects


def _assert_can_manage(current_user: CurrentUser, project) -> None:
    """ADMIN, HR, and MANAGER can manage any project."""
    if current_user.role in (UserRole.ADMIN, UserRole.HR, UserRole.MANAGER):
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to manage this project")


@router.get("", response_model=list[ProjectOut])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("projects", "read")),
) -> list[ProjectOut]:
    projects = await project_service.list_projects(db, current_user, scope)
    return await _with_progress_many(db, projects)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> ProjectOut:
    project = await project_service.create_project(db, current_user, payload)
    return await _with_progress(db, project)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("projects", "read")),
) -> ProjectOut:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return await _with_progress(db, project)


@router.put("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> ProjectOut:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    _assert_can_manage(current_user, project)
    updated = await project_service.update_project(db, current_user, project, payload)
    return await _with_progress(db, updated)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> None:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    _assert_can_manage(current_user, project)
    await project_service.soft_delete_project(db, current_user, project)


@router.get("/{project_id}/members", response_model=list[ProjectMemberOut])
async def list_members(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("projects", "read")),
) -> list[ProjectMemberOut]:
    return await project_service.list_members(db, project_id)


@router.post("/{project_id}/members", response_model=ProjectMemberOut, status_code=status.HTTP_201_CREATED)
async def add_member(
    project_id: uuid.UUID,
    payload: ProjectMemberCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> ProjectMemberOut:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    _assert_can_manage(current_user, project)
    return await project_service.add_member(db, current_user, project, payload)


@router.delete("/{project_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    project_id: uuid.UUID,
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> None:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    _assert_can_manage(current_user, project)
    members = await project_service.list_members(db, project_id)
    member = next((m for m in members if m.id == member_id), None)
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    await project_service.remove_member(db, current_user, project, member)


@router.post("/{project_id}/services", status_code=status.HTTP_204_NO_CONTENT)
async def link_service(
    project_id: uuid.UUID,
    payload: ProjectServiceLink,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> None:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    _assert_can_manage(current_user, project)
    await project_service.link_service(db, project, payload.service_id)


@router.delete("/{project_id}/services/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_service(
    project_id: uuid.UUID,
    service_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> None:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    _assert_can_manage(current_user, project)
    await project_service.unlink_service(db, project, service_id)


@router.get("/{project_id}/timeline", response_model=list[ProjectTimelineOut])
async def get_timeline(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("projects", "read")),
) -> list[ProjectTimelineOut]:
    return await project_service.get_timeline(db, project_id)


@router.get("/{project_id}/history", response_model=ProjectHistoryOut)
async def get_history(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("projects", "read")),
) -> ProjectHistoryOut:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return await project_service.get_project_history(db, project)
