import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.auth.permissions import Scope
from app.auth.security import hash_password
from app.config import settings
from app.models.employee import Employee
from app.models.user import User
from app.schemas.employee import EmployeeCreate, EmployeeUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict

_EMPLOYEE_CODE_RE = re.compile(r"(?:seed-)?EMP-(\d+)$")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]")


async def _generate_employee_email(db: AsyncSession, full_name: str) -> str:
    """<first-name>@COMPANY_EMAIL_DOMAIN, lowercased and stripped of anything but
    letters/digits; a numeric suffix (aqib2@, aqib3@, ...) is appended on a collision."""
    first_name = full_name.strip().split()[0] if full_name.strip() else "user"
    base = _NON_ALNUM_RE.sub("", first_name.lower()) or "user"
    domain = settings.company_email_domain

    candidate = f"{base}@{domain}"
    suffix = 2
    while True:
        result = await db.execute(select(User.id).where(User.email == candidate))
        if result.scalar_one_or_none() is None:
            return candidate
        candidate = f"{base}{suffix}@{domain}"
        suffix += 1


async def _generate_employee_code(db: AsyncSession) -> str:
    """Next sequential EMP-0001-style code, based on the highest existing one
    (seed data's seed-EMP-### codes count too, so numbering continues past them)."""
    result = await db.execute(select(Employee.employee_code))
    highest = 0
    for (code,) in result:
        match = _EMPLOYEE_CODE_RE.search(code)
        if match:
            highest = max(highest, int(match.group(1)))
    return f"EMP-{highest + 1:04d}"


async def _attach_is_super_admin(db: AsyncSession, employees: list[Employee]) -> list[Employee]:
    if not employees:
        return employees
    user_ids = [e.user_id for e in employees]
    result = await db.execute(
        select(User.id, User.is_super_admin).where(User.id.in_(user_ids), User.is_super_admin.is_(True))
    )
    super_admin_user_ids = {row[0] for row in result.all()}
    for e in employees:
        e.is_super_admin = e.user_id in super_admin_user_ids  # type: ignore[attr-defined]
    return employees


async def list_employees(db: AsyncSession, current_user: CurrentUser, scope: Scope) -> list[Employee]:
    query = select(Employee).where(Employee.deleted_at.is_(None))
    if scope == Scope.OWN:
        query = query.where(Employee.id == current_user.employee_id)
    elif scope == Scope.TEAM:
        query = query.where(
            (Employee.manager_id == current_user.employee_id)
            | (Employee.id == current_user.employee_id)
        )
    result = await db.execute(query.order_by(Employee.full_name))
    employees = list(result.scalars().all())
    return await _attach_is_super_admin(db, employees)


async def get_employee(db: AsyncSession, employee_id: uuid.UUID) -> Employee | None:
    result = await db.execute(
        select(Employee).where(Employee.id == employee_id, Employee.deleted_at.is_(None))
    )
    employee = result.scalar_one_or_none()
    if employee is not None:
        await _attach_is_super_admin(db, [employee])
    return employee


async def create_employee(db: AsyncSession, current_user: CurrentUser, payload: EmployeeCreate) -> Employee:
    if payload.email is not None:
        email = str(payload.email).strip().lower()
        conflict = await db.execute(select(User.id).where(User.email == email))
        if conflict.scalar_one_or_none() is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Email is already in use")
    else:
        email = await _generate_employee_email(db, payload.full_name)
    user = User(email=email, password_hash=hash_password(payload.password), role=payload.role)
    db.add(user)
    await db.flush()

    employee_code = await _generate_employee_code(db)
    employee = Employee(
        user_id=user.id,
        employee_code=employee_code,
        full_name=payload.full_name,
        phone=payload.phone,
        designation=payload.designation,
        department_id=payload.department_id,
        manager_id=payload.manager_id,
        skills=payload.skills,
        joining_date=payload.joining_date,
        bio=payload.bio,
    )
    db.add(employee)
    await db.flush()

    await record_audit_log(
        db,
        user_id=current_user.id,
        action="create",
        entity_type="employee",
        entity_id=employee.id,
        new_value={"full_name": employee.full_name, "employee_code": employee.employee_code},
    )
    await db.commit()
    await db.refresh(employee)
    employee.email = email  # type: ignore[attr-defined] # transient — for EmployeeCreateOut only
    employee.is_super_admin = False  # type: ignore[attr-defined] # a brand-new account is never the Super Admin
    return employee


async def update_employee(
    db: AsyncSession, current_user: CurrentUser, employee: Employee, payload: EmployeeUpdate
) -> Employee:
    old_value = {
        "employment_status": employee.employment_status.value,
        "designation": employee.designation,
    }
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(employee, field, value)

    await record_audit_log(
        db,
        user_id=current_user.id,
        action="update",
        entity_type="employee",
        entity_id=employee.id,
        old_value=old_value,
        new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(employee)
    await _attach_is_super_admin(db, [employee])
    return employee


async def soft_delete_employee(db: AsyncSession, current_user: CurrentUser, employee: Employee) -> None:
    from datetime import datetime, timezone

    from fastapi import HTTPException, status

    user_result = await db.execute(select(User.is_super_admin).where(User.id == employee.user_id))
    if user_result.scalar_one_or_none():
        raise HTTPException(status.HTTP_403_FORBIDDEN, "The Super Admin's employee profile cannot be deleted")

    employee.deleted_at = datetime.now(timezone.utc)
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="delete",
        entity_type="employee",
        entity_id=employee.id,
        old_value={"deleted_at": None},
        new_value={"deleted_at": employee.deleted_at.isoformat()},
    )
    await db.commit()
