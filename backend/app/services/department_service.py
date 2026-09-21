import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.models.department import Department
from app.schemas.department import DepartmentCreate
from app.services.audit import record_audit_log


async def list_departments(db: AsyncSession) -> list[Department]:
    result = await db.execute(select(Department).order_by(Department.name))
    return list(result.scalars().all())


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
