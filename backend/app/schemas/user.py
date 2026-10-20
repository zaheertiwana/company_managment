import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.enums import UserRole


class UserOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    role: UserRole
    is_active: bool
    is_super_admin: bool
    last_login_at: datetime | None
    failed_login_attempts: int
    is_locked: bool

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    # is_super_admin is intentionally absent — it must never be settable through the API.
    email: EmailStr | None = None
    role: UserRole | None = None
    is_active: bool | None = None


class ResetPasswordRequest(BaseModel):
    new_password: str
