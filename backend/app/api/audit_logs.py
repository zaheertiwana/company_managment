import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.audit_log import AuditLogOut
from app.services import audit_log_service

router = APIRouter(prefix="/api/audit-logs", tags=["audit-logs"])


@router.get("", response_model=list[AuditLogOut])
async def list_audit_logs(
    entity_type: str | None = Query(default=None),
    entity_id: uuid.UUID | None = Query(default=None),
    action: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("audit_logs", "read")),
) -> list[AuditLogOut]:
    return await audit_log_service.list_audit_logs(
        db, entity_type=entity_type, entity_id=entity_id, action=action
    )
