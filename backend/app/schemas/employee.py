import uuid
from datetime import date, datetime

from pydantic import BaseModel, EmailStr

from app.models.enums import EmploymentStatus, UserRole


class EmployeeCreate(BaseModel):
    # employee_code is intentionally absent — it's auto-generated server-side.
    email: EmailStr
    password: str
    role: UserRole = UserRole.EMPLOYEE
    full_name: str
    phone: str | None = None
    designation: str | None = None
    department_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    skills: list[str] | None = None
    joining_date: date | None = None
    bio: str | None = None


class EmployeeUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    designation: str | None = None
    department_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    skills: list[str] | None = None
    employment_status: EmploymentStatus | None = None
    bio: str | None = None
    photo_url: str | None = None


class EmployeeOut(BaseModel):
    id: uuid.UUID
    employee_code: str
    full_name: str
    photo_url: str | None
    phone: str | None
    designation: str | None
    department_id: uuid.UUID | None
    manager_id: uuid.UUID | None
    skills: list[str] | None
    joining_date: date | None
    employment_status: EmploymentStatus
    bio: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
