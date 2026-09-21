import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import ServiceCategory, ServiceStatus


class ServiceCreate(BaseModel):
    name: str
    slug: str
    description: str | None = None
    category: ServiceCategory
    technologies: list[str] | None = None
    pricing: float | None = None
    is_public: bool = False


class ServiceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: ServiceCategory | None = None
    technologies: list[str] | None = None
    pricing: float | None = None
    status: ServiceStatus | None = None
    is_public: bool | None = None


class ServiceOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    category: ServiceCategory
    technologies: list[str] | None
    pricing: float | None
    status: ServiceStatus
    is_public: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
