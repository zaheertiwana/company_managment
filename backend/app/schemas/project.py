import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import Priority, ProjectStatus


class ProjectCreate(BaseModel):
    name: str
    slug: str
    client_id: uuid.UUID | None = None
    description: str | None = None
    project_type: str | None = None
    start_date: date | None = None
    expected_end_date: date | None = None
    budget: float | None = None
    priority: Priority = Priority.MEDIUM
    manager_id: uuid.UUID | None = None
    technologies: list[str] | None = None
    requirements: str | None = None
    notes: str | None = None
    is_public: bool = False


class ProjectUpdate(BaseModel):
    name: str | None = None
    client_id: uuid.UUID | None = None
    description: str | None = None
    project_type: str | None = None
    start_date: date | None = None
    expected_end_date: date | None = None
    actual_end_date: date | None = None
    budget: float | None = None
    priority: Priority | None = None
    status: ProjectStatus | None = None
    manager_id: uuid.UUID | None = None
    technologies: list[str] | None = None
    requirements: str | None = None
    notes: str | None = None
    is_public: bool | None = None


class ProjectOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    client_id: uuid.UUID | None
    description: str | None
    project_type: str | None
    start_date: date | None
    expected_end_date: date | None
    actual_end_date: date | None
    budget: float | None
    priority: Priority
    status: ProjectStatus
    manager_id: uuid.UUID | None
    technologies: list[str] | None
    requirements: str | None
    notes: str | None
    is_public: bool
    # Average of milestone progress_percentage values (0 when there are no milestones).
    progress_percentage: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectMemberCreate(BaseModel):
    employee_id: uuid.UUID
    role_on_project: str | None = None


class ProjectMemberOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    role_on_project: str | None
    joined_at: datetime
    left_at: datetime | None

    model_config = {"from_attributes": True}


class ProjectServiceLink(BaseModel):
    service_id: uuid.UUID


class ProjectTimelineOut(BaseModel):
    id: uuid.UUID
    event_type: str
    title: str
    description: str | None
    event_date: datetime

    model_config = {"from_attributes": True}


class ProjectHistoryOut(BaseModel):
    """Full traceability rollup for a single project: team, tasks, hours, timeline."""

    project: ProjectOut
    members: list[ProjectMemberOut]
    service_ids: list[uuid.UUID]
    task_count: int
    completed_task_count: int
    cancelled_task_count: int
    total_hours_logged: float
    timeline: list[ProjectTimelineOut]
