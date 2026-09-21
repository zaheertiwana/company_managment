import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.enums import ClientStatus


class ClientCreate(BaseModel):
    name: str
    company: str | None = None
    industry: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    website: str | None = None
    country: str | None = None
    address: str | None = None
    description: str | None = None
    notes: str | None = None


class ClientUpdate(BaseModel):
    name: str | None = None
    company: str | None = None
    industry: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    website: str | None = None
    country: str | None = None
    address: str | None = None
    description: str | None = None
    status: ClientStatus | None = None
    notes: str | None = None


class ClientOut(BaseModel):
    id: uuid.UUID
    name: str
    company: str | None
    industry: str | None
    email: str | None
    phone: str | None
    website: str | None
    country: str | None
    address: str | None
    description: str | None
    status: ClientStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
