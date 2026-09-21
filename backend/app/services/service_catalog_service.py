"""Business logic for the Service (offering) entity. Named service_catalog_service to
avoid clashing with the generic 'services' package name."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.models.service import Service
from app.schemas.service import ServiceCreate, ServiceUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict


async def list_services(db: AsyncSession, *, public_only: bool = False) -> list[Service]:
    query = select(Service)
    if public_only:
        query = query.where(Service.is_public.is_(True))
    result = await db.execute(query.order_by(Service.name))
    return list(result.scalars().all())


async def get_service(db: AsyncSession, service_id: uuid.UUID) -> Service | None:
    result = await db.execute(select(Service).where(Service.id == service_id))
    return result.scalar_one_or_none()


async def create_service(db: AsyncSession, current_user: CurrentUser, payload: ServiceCreate) -> Service:
    service = Service(**payload.model_dump())
    db.add(service)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="service",
        entity_id=service.id, new_value={"name": service.name},
    )
    await db.commit()
    await db.refresh(service)
    return service


async def update_service(
    db: AsyncSession, current_user: CurrentUser, service: Service, payload: ServiceUpdate
) -> Service:
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(service, field) for field in changes}
    for field, value in changes.items():
        setattr(service, field, value)
    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="service",
        entity_id=service.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(service)
    return service
