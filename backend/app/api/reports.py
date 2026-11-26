import calendar
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.models.enums import UserRole
from app.schemas.project import ProjectHistoryOut
from app.schemas.report import CompanyReportOut, EmployeeReportOut, MonthlyAttendanceReportOut, WorkReportOut
from app.services import project_service, report_service

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _assert_can_view_company_reports(current_user: CurrentUser) -> None:
    if current_user.role not in (UserRole.ADMIN, UserRole.HR):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only ADMIN and HR may view this report")


def _assert_can_view_work_reports(current_user: CurrentUser) -> None:
    if current_user.role not in (UserRole.ADMIN, UserRole.HR, UserRole.MANAGER):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only Admin, HR, and Manager may view work reports")


def _resolve_work_report_range(
    *,
    day: date | None,
    month: int | None,
    year: int | None,
    date_from: date | None,
    date_to: date | None,
) -> tuple[date, date]:
    if day is not None:
        return day, day
    if year is not None and month is not None:
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)
    if date_from is not None or date_to is not None:
        start = date_from or date_to
        end = date_to or date_from
        assert start is not None and end is not None
        return start, end
    today = date.today()
    return today, today


@router.get("/company", response_model=CompanyReportOut)
async def company_report(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> CompanyReportOut:
    _assert_can_view_company_reports(current_user)
    return await report_service.get_company_report(db)


@router.get("/attendance/monthly", response_model=MonthlyAttendanceReportOut)
async def monthly_attendance_report(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> MonthlyAttendanceReportOut:
    _assert_can_view_company_reports(current_user)
    return await report_service.get_monthly_attendance_report(db, year, month, employee_id)


@router.get("/attendance/monthly/export")
async def export_monthly_attendance_report(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    _assert_can_view_company_reports(current_user)
    report = await report_service.get_monthly_attendance_report(db, year, month, employee_id)
    content = report_service.build_monthly_attendance_excel(report)
    filename = f"attendance-{year}-{month:02d}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/work", response_model=WorkReportOut)
async def work_report(
    day: date | None = Query(default=None),
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> WorkReportOut:
    _assert_can_view_work_reports(current_user)
    if (year is None) ^ (month is None):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Provide both year and month together")
    start, end = _resolve_work_report_range(
        day=day, month=month, year=year, date_from=date_from, date_to=date_to
    )
    return await report_service.get_work_report(
        db, date_from=start, date_to=end, employee_id=employee_id
    )


@router.get("/work/export")
async def export_work_report(
    day: date | None = Query(default=None),
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    employee_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> Response:
    _assert_can_view_work_reports(current_user)
    if (year is None) ^ (month is None):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Provide both year and month together")
    start, end = _resolve_work_report_range(
        day=day, month=month, year=year, date_from=date_from, date_to=date_to
    )
    report = await report_service.get_work_report(
        db, date_from=start, date_to=end, employee_id=employee_id
    )
    content = report_service.build_work_report_excel(report)
    filename = f"work-report-{start.isoformat()}-to-{end.isoformat()}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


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
