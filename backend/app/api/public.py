from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.contact import ContactMessageCreate, ContactMessageOut
from app.schemas.public import PublicProjectOut, PublicServiceOut, PublicStatsOut, PublicTeamMemberOut
from app.services import contact_service, public_service
from app.utils.rate_limit import limiter

router = APIRouter(prefix="/api/public", tags=["public"])


@router.post("/contact", response_model=ContactMessageOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def submit_contact_message(
    request: Request, payload: ContactMessageCreate, db: AsyncSession = Depends(get_db)
) -> ContactMessageOut:
    return await contact_service.create_contact_message(db, payload)


@router.get("/services", response_model=list[PublicServiceOut])
async def list_services(db: AsyncSession = Depends(get_db)) -> list[PublicServiceOut]:
    return await public_service.list_public_services(db)


@router.get("/projects", response_model=list[PublicProjectOut])
async def list_projects(db: AsyncSession = Depends(get_db)) -> list[PublicProjectOut]:
    return await public_service.list_public_projects(db)


@router.get("/projects/{slug}", response_model=PublicProjectOut)
async def get_project(slug: str, db: AsyncSession = Depends(get_db)) -> PublicProjectOut:
    project = await public_service.get_public_project_by_slug(db, slug)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


@router.get("/team", response_model=list[PublicTeamMemberOut])
async def list_team(db: AsyncSession = Depends(get_db)) -> list[PublicTeamMemberOut]:
    return await public_service.list_public_team(db)


@router.get("/stats", response_model=PublicStatsOut)
async def get_stats(db: AsyncSession = Depends(get_db)) -> PublicStatsOut:
    return await public_service.get_public_stats(db)
