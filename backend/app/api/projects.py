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
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _assert_can_manage(current_user: CurrentUser, project) -> None:
    """ADMIN and HR can manage any project; MANAGER only the projects they manage."""
    if current_user.role in (UserRole.ADMIN, UserRole.HR):
        return
    if current_user.role == UserRole.MANAGER and project.manager_id == current_user.employee_id:
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to manage this project")


@router.get("", response_model=list[ProjectOut])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("projects", "read")),
) -> list[ProjectOut]:
    return await project_service.list_projects(db, current_user, scope)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("projects", "write")),
) -> ProjectOut:
    if current_user.role == UserRole.MANAGER and payload.manager_id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Managers may only create projects they manage")
    return await project_service.create_project(db, current_user, payload)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("projects", "read")),
) -> ProjectOut:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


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
    return await project_service.update_project(db, current_user, project, payload)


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
