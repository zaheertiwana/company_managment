import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.models.enums import UserRole
from app.schemas.project import ProjectHistoryOut
from app.schemas.report import CompanyReportOut, EmployeeReportOut
from app.services import project_service, report_service

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/company", response_model=CompanyReportOut)
async def company_report(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> CompanyReportOut:
    if current_user.role not in (UserRole.ADMIN, UserRole.HR):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only ADMIN and HR may view the company report")
    return await report_service.get_company_report(db)


@router.get("/employee/{employee_id}", response_model=EmployeeReportOut)
async def employee_report(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("reports", "read")),
) -> EmployeeReportOut:
    if scope == Scope.OWN and employee_id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this employee's report")
    return await report_service.get_employee_report(db, employee_id)


@router.get("/project/{project_id}", response_model=ProjectHistoryOut)
async def project_report(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _scope: Scope = Depends(require_permission("projects", "read")),
) -> ProjectHistoryOut:
    project = await project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return await project_service.get_project_history(db, project)
