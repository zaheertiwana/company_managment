import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.models.department import Department
from app.schemas.department import DepartmentCreate, DepartmentUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict


async def list_departments(db: AsyncSession) -> list[Department]:
    result = await db.execute(select(Department).order_by(Department.name))
    return list(result.scalars().all())


async def get_department(db: AsyncSession, department_id: uuid.UUID) -> Department | None:
    result = await db.execute(select(Department).where(Department.id == department_id))
    return result.scalar_one_or_none()


async def create_department(
    db: AsyncSession, current_user: CurrentUser, payload: DepartmentCreate
) -> Department:
    department = Department(**payload.model_dump())
    db.add(department)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="department",
        entity_id=department.id, new_value={"name": department.name},
    )
    await db.commit()
    await db.refresh(department)
    return department


async def update_department(
    db: AsyncSession, current_user: CurrentUser, department: Department, payload: DepartmentUpdate
) -> Department:
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(department, field) for field in changes}
    for field, value in changes.items():
        setattr(department, field, value)
    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="department",
        entity_id=department.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(department)
    return department
