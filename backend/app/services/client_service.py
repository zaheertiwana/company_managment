import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.models.client import Client
from app.schemas.client import ClientCreate, ClientUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict


async def list_clients(db: AsyncSession) -> list[Client]:
    result = await db.execute(
        select(Client).where(Client.deleted_at.is_(None)).order_by(Client.name)
    )
    return list(result.scalars().all())


async def get_client(db: AsyncSession, client_id: uuid.UUID) -> Client | None:
    result = await db.execute(
        select(Client).where(Client.id == client_id, Client.deleted_at.is_(None))
    )
    return result.scalar_one_or_none()


async def create_client(db: AsyncSession, current_user: CurrentUser, payload: ClientCreate) -> Client:
    client = Client(**payload.model_dump())
    db.add(client)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="client",
        entity_id=client.id, new_value={"name": client.name},
    )
    await db.commit()
    await db.refresh(client)
    return client


async def update_client(
    db: AsyncSession, current_user: CurrentUser, client: Client, payload: ClientUpdate
) -> Client:
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(client, field) for field in changes}
    for field, value in changes.items():
        setattr(client, field, value)
    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="client",
        entity_id=client.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(client)
    return client


async def soft_delete_client(db: AsyncSession, current_user: CurrentUser, client: Client) -> None:
    from datetime import datetime, timezone

    client.deleted_at = datetime.now(timezone.utc)
    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="client",
        entity_id=client.id, new_value={"deleted_at": client.deleted_at.isoformat()},
    )
    await db.commit()
