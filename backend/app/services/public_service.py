from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.client import Client
from app.models.document import Document
from app.models.employee import Employee
from app.models.enums import EmploymentStatus, ProjectStatus, ServiceStatus
from app.models.project import Project, ProjectService
from app.models.service import Service


async def list_public_services(db: AsyncSession) -> list[Service]:
    result = await db.execute(
        select(Service)
        .where(Service.is_public.is_(True), Service.status == ServiceStatus.ACTIVE)
        .order_by(Service.name)
    )
    return list(result.scalars().all())


async def _project_extras(db: AsyncSession, project: Project) -> dict:
    client = None
    if project.client_id is not None:
        client_result = await db.execute(select(Client).where(Client.id == project.client_id))
        client = client_result.scalar_one_or_none()

    services_result = await db.execute(
        select(Service.name)
        .join(ProjectService, ProjectService.service_id == Service.id)
        .where(ProjectService.project_id == project.id)
    )
    services = list(services_result.scalars().all())

    screenshots_result = await db.execute(
        select(Document.file_url).where(
            Document.entity_type == "project", Document.entity_id == project.id, Document.is_public.is_(True)
        )
    )
    screenshots = list(screenshots_result.scalars().all())

    duration_days = None
    end_date = project.actual_end_date or project.expected_end_date
    if project.start_date and end_date:
        duration_days = (end_date - project.start_date).days

    return {
        "client_company": client.company if client else None,
        "client_industry": client.industry if client else None,
        "services": services,
        "screenshots": screenshots,
        "end_date": end_date,
        "duration_days": duration_days,
    }


async def list_public_projects(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(Project)
        .where(Project.is_public.is_(True), Project.deleted_at.is_(None))
        .order_by(Project.actual_end_date.desc().nulls_last(), Project.created_at.desc())
    )
    projects = list(result.scalars().all())

    output = []
    for project in projects:
        extras = await _project_extras(db, project)
        output.append({
            "id": project.id, "name": project.name, "slug": project.slug,
            "description": project.description, "project_type": project.project_type,
            "technologies": project.technologies, "status": project.status,
            "start_date": project.start_date, **extras,
        })
    return output


async def get_public_project_by_slug(db: AsyncSession, slug: str) -> dict | None:
    result = await db.execute(
        select(Project).where(Project.slug == slug, Project.is_public.is_(True), Project.deleted_at.is_(None))
    )
    project = result.scalar_one_or_none()
    if project is None:
        return None
    extras = await _project_extras(db, project)
    return {
        "id": project.id, "name": project.name, "slug": project.slug,
        "description": project.description, "project_type": project.project_type,
        "technologies": project.technologies, "status": project.status,
        "start_date": project.start_date, **extras,
    }


async def list_public_team(db: AsyncSession) -> list[Employee]:
    result = await db.execute(
        select(Employee)
        .where(Employee.deleted_at.is_(None), Employee.employment_status == EmploymentStatus.ACTIVE)
        .order_by(Employee.joining_date)
    )
    return list(result.scalars().all())


async def get_public_stats(db: AsyncSession) -> dict:
    completed_result = await db.execute(
        select(func.count(Project.id)).where(
            Project.is_public.is_(True), Project.status == ProjectStatus.COMPLETED, Project.deleted_at.is_(None)
        )
    )
    completed_projects = completed_result.scalar_one()

    clients_result = await db.execute(
        select(func.count(func.distinct(Project.client_id))).where(
            Project.is_public.is_(True), Project.deleted_at.is_(None), Project.client_id.is_not(None)
        )
    )
    active_clients = clients_result.scalar_one()

    services_result = await db.execute(
        select(func.count(Service.id)).where(Service.is_public.is_(True), Service.status == ServiceStatus.ACTIVE)
    )
    services_offered = services_result.scalar_one()

    team_result = await db.execute(
        select(func.count(Employee.id)).where(
            Employee.deleted_at.is_(None), Employee.employment_status == EmploymentStatus.ACTIVE
        )
    )
    team_size = team_result.scalar_one()

    return {
        "completed_projects": completed_projects,
        "active_clients": active_clients,
        "services_offered": services_offered,
        "team_size": team_size,
    }
