import uuid
from datetime import date

from pydantic import BaseModel

from app.models.enums import ProjectStatus, ServiceCategory


class PublicServiceOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    category: ServiceCategory
    technologies: list[str] | None


class PublicProjectOut(BaseModel):
    """Deliberately excludes budget, internal notes, requirements, and any client
    contact info — only fields explicitly safe for an external audience."""

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    project_type: str | None
    client_company: str | None
    client_industry: str | None
    technologies: list[str] | None
    services: list[str]
    status: ProjectStatus
    start_date: date | None
    end_date: date | None
    duration_days: int | None
    screenshots: list[str]


class PublicTeamMemberOut(BaseModel):
    full_name: str
    designation: str | None
    photo_url: str | None
    bio: str | None


class PublicStatsOut(BaseModel):
    completed_projects: int
    active_clients: int
    services_offered: int
    team_size: int
