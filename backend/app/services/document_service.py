import uuid

import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.models.document import Document
from app.models.employee import Employee
from app.models.enums import UserRole
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.services.audit import record_audit_log
from app.utils import cloudinary_client  # noqa: F401  (configures the SDK on import)


async def _can_access_project(db: AsyncSession, current_user: CurrentUser, project_id: uuid.UUID) -> bool:
    if current_user.role in (UserRole.ADMIN, UserRole.HR):
        return True
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project = project_result.scalar_one_or_none()
    if project is None:
        return False
    if project.manager_id == current_user.employee_id:
        return True
    member_result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.employee_id == current_user.employee_id,
            ProjectMember.left_at.is_(None),
        )
    )
    return member_result.scalar_one_or_none() is not None


async def _can_access_entity(
    db: AsyncSession, current_user: CurrentUser, entity_type: str, entity_id: uuid.UUID
) -> bool:
    """Project/task attachments are shared team media: visibility follows whether the
    caller can see the underlying project, not who personally uploaded the file."""
    if entity_type == "project":
        return await _can_access_project(db, current_user, entity_id)
    if entity_type == "task":
        task_result = await db.execute(select(Task).where(Task.id == entity_id))
        task = task_result.scalar_one_or_none()
        if task is None:
            return False
        return await _can_access_project(db, current_user, task.project_id)
    return True


async def upload_document(
    db: AsyncSession,
    current_user: CurrentUser,
    file: UploadFile,
    entity_type: str,
    entity_id: uuid.UUID,
    is_public: bool,
) -> Document:
    if not await _can_access_entity(db, current_user, entity_type, entity_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to attach files to this record")

    result = await run_in_threadpool(
        cloudinary.uploader.upload,
        file.file,
        folder=f"company-management/{entity_type}",
        resource_type="auto",
    )

    document = Document(
        file_name=file.filename or "upload",
        file_type=file.content_type or "application/octet-stream",
        file_url=result["secure_url"],
        cloudinary_public_id=result.get("public_id"),
        uploaded_by=current_user.employee_id,
        entity_type=entity_type,
        entity_id=entity_id,
        is_public=is_public,
    )
    db.add(document)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="upload", entity_type="document",
        entity_id=document.id, new_value={"file_name": document.file_name, "attached_to": f"{entity_type}:{entity_id}"},
    )
    await db.commit()
    await db.refresh(document)
    return document


async def list_documents(
    db: AsyncSession, current_user: CurrentUser, scope: Scope, entity_type: str, entity_id: uuid.UUID
) -> list[Document]:
    query = select(Document).where(Document.entity_type == entity_type, Document.entity_id == entity_id)

    if entity_type in ("project", "task"):
        if not await _can_access_entity(db, current_user, entity_type, entity_id):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view files on this record")
        # Shared team media: everyone who can see the project/task sees all its files.
    elif scope == Scope.OWN:
        query = query.where(Document.uploaded_by == current_user.employee_id)
    elif scope == Scope.TEAM:
        query = query.join(Employee, Employee.id == Document.uploaded_by).where(
            (Employee.manager_id == current_user.employee_id) | (Employee.id == current_user.employee_id)
        )

    result = await db.execute(query.order_by(Document.created_at.desc()))
    return list(result.scalars().all())
