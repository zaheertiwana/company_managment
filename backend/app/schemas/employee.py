import uuid
from datetime import date, datetime

from pydantic import BaseModel, EmailStr

from app.models.enums import EmploymentStatus, UserRole


class EmployeeCreate(BaseModel):
    # employee_code is always auto-generated. email is optional — when omitted it is
    # derived from full_name + COMPANY_EMAIL_DOMAIN.
    password: str
    role: UserRole = UserRole.EMPLOYEE
    full_name: str
    email: EmailStr | None = None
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
    joining_date: date | None = None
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
    # True when this employee's linked account is the protected Super Admin —
    # the frontend uses this to hide the Delete button rather than let it 403.
    is_super_admin: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EmployeeCreateOut(EmployeeOut):
    """Only the create response includes the auto-generated login email, so the
    admin can see it once — it's not part of the Employee profile data elsewhere."""

    email: str
