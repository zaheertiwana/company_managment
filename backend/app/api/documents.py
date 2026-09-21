import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.document import DocumentOut
from app.services import document_service

router = APIRouter(prefix="/api/documents", tags=["documents"])

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB — covers short video clips as well as images/PDFs


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    entity_type: str = Form(...),
    entity_id: uuid.UUID = Form(...),
    is_public: bool = Form(default=False),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    _scope: Scope = Depends(require_permission("documents", "write")),
) -> DocumentOut:
    if current_user.employee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No employee profile linked to this account")

    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File exceeds 50 MB limit")
    await file.seek(0)

    return await document_service.upload_document(db, current_user, file, entity_type, entity_id, is_public)


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    entity_type: str = Query(...),
    entity_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("documents", "read")),
) -> list[DocumentOut]:
    return await document_service.list_documents(db, current_user, scope, entity_type, entity_id)
