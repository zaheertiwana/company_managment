import calendar
import uuid
from datetime import date, datetime, timezone
from io import BytesIO
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.attendance import Attendance
from app.models.client import Client
from app.models.daily_work import DailyWorkUpdate
from app.models.employee import Employee
from app.models.enums import AttendanceStatus, EmploymentStatus, ProjectStatus
from app.models.project import Project, ProjectMember
from app.models.service import Service
from app.services.attendance_service import skipped_minutes_for_shift

BUSINESS_TZ = ZoneInfo(settings.business_timezone)

PRESENT_STATUSES = frozenset({AttendanceStatus.PRESENT, AttendanceStatus.HALF_DAY})


async def get_company_report(db: AsyncSession) -> dict:
    today_local = datetime.now(timezone.utc).astimezone(BUSINESS_TZ).date()

    async def count(query) -> int:
        result = await db.execute(select(func.count()).select_from(query.subquery()))
        return result.scalar_one()

    total_employees = await count(select(Employee.id).where(Employee.deleted_at.is_(None)))
    active_employees = await count(
        select(Employee.id).where(
            Employee.deleted_at.is_(None), Employee.employment_status == EmploymentStatus.ACTIVE
        )
    )
    total_projects = await count(select(Project.id).where(Project.deleted_at.is_(None)))
    active_projects = await count(
        select(Project.id).where(Project.deleted_at.is_(None), Project.status == ProjectStatus.IN_PROGRESS)
    )
    completed_projects = await count(
        select(Project.id).where(Project.deleted_at.is_(None), Project.status == ProjectStatus.COMPLETED)
    )
    upcoming_projects = await count(
        select(Project.id).where(Project.deleted_at.is_(None), Project.status == ProjectStatus.UPCOMING)
    )
    total_clients = await count(select(Client.id).where(Client.deleted_at.is_(None)))
    total_services = await count(select(Service.id))
    present_today = await count(
        select(Attendance.id).where(
            Attendance.work_date == today_local,
            Attendance.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.HALF_DAY]),
        )
    )

    return {
        "total_employees": total_employees,
        "active_employees": active_employees,
        "total_projects": total_projects,
        "active_projects": active_projects,
        "completed_projects": completed_projects,
        "upcoming_projects": upcoming_projects,
        "total_clients": total_clients,
        "total_services": total_services,
        "present_today": present_today,
    }


async def get_employee_report(db: AsyncSession, employee_id: uuid.UUID) -> dict:
    employee_result = await db.execute(
        select(Employee).where(Employee.id == employee_id, Employee.deleted_at.is_(None))
    )
    employee = employee_result.scalar_one_or_none()
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")

    project_count_result = await db.execute(
        select(func.count(func.distinct(ProjectMember.project_id))).where(
            ProjectMember.employee_id == employee_id, ProjectMember.left_at.is_(None)
        )
    )
    project_count = project_count_result.scalar_one()

    # Hours from completed attendance days (check-in → check-out).
    minutes_result = await db.execute(
        select(func.coalesce(func.sum(Attendance.total_minutes), 0)).where(
            Attendance.employee_id == employee_id,
            Attendance.total_minutes.is_not(None),
        )
    )
    total_hours = round(float(minutes_result.scalar_one()) / 60.0, 2)

    attendance_counts_result = await db.execute(
        select(Attendance.status, func.count(Attendance.id))
        .where(Attendance.employee_id == employee_id)
        .group_by(Attendance.status)
    )
    attendance_counts = dict(attendance_counts_result.all())

    return {
        "employee_id": employee.id,
        "full_name": employee.full_name,
        "project_count": project_count,
        "total_hours_logged": total_hours,
        "attendance_present": attendance_counts.get(AttendanceStatus.PRESENT, 0),
        "attendance_absent": attendance_counts.get(AttendanceStatus.ABSENT, 0),
        "attendance_half_day": attendance_counts.get(AttendanceStatus.HALF_DAY, 0),
    }


def _month_date_range(year: int, month: int) -> tuple[date, date]:
    if month < 1 or month > 12:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Month must be between 1 and 12")
    if year < 2000 or year > 2100:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Year is out of range")
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def format_short_by_minutes(minutes: int) -> str:
    hours, mins = divmod(max(0, minutes), 60)
    return f"{hours}h {mins}m"


async def get_monthly_attendance_report(
    db: AsyncSession,
    year: int,
    month: int,
    employee_id: uuid.UUID | None = None,
) -> dict:
    date_from, date_to = _month_date_range(year, month)

    emp_query = select(Employee).where(Employee.deleted_at.is_(None))
    if employee_id is not None:
        emp_query = emp_query.where(Employee.id == employee_id)
    else:
        emp_query = emp_query.where(Employee.employment_status == EmploymentStatus.ACTIVE)
    emp_query = emp_query.order_by(Employee.full_name)
    employees = list((await db.execute(emp_query)).scalars().all())
    if employee_id is not None and not employees:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")

    employee_ids = [e.id for e in employees]
    if not employee_ids:
        return {"year": year, "month": month, "rows": []}

    att_result = await db.execute(
        select(Attendance).where(
            Attendance.employee_id.in_(employee_ids),
            Attendance.work_date >= date_from,
            Attendance.work_date <= date_to,
        )
    )
    records = list(att_result.scalars().all())

    by_employee: dict[uuid.UUID, list[Attendance]] = {eid: [] for eid in employee_ids}
    for row in records:
        by_employee.setdefault(row.employee_id, []).append(row)

    rows = []
    for emp in employees:
        presents = 0
        absents = 0
        short_by_minutes = 0
        for rec in by_employee.get(emp.id, []):
            if rec.status in PRESENT_STATUSES:
                presents += 1
            elif rec.status == AttendanceStatus.ABSENT:
                absents += 1
            short = skipped_minutes_for_shift(rec.total_minutes)
            if short:
                short_by_minutes += short
        rows.append(
            {
                "employee_id": emp.id,
                "employee_code": emp.employee_code,
                "full_name": emp.full_name,
                "presents": presents,
                "absents": absents,
                "short_by_minutes": short_by_minutes,
            }
        )

    return {"year": year, "month": month, "rows": rows}


def build_monthly_attendance_excel(report: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    month_label = f"{report['year']}-{report['month']:02d}"
    ws.title = f"Attendance {month_label}"[:31]
    ws.append(["Employee Code", "Employee Name", "Presents", "Absents", "Short By"])
    for row in report["rows"]:
        ws.append(
            [
                row["employee_code"],
                row["full_name"],
                row["presents"],
                row["absents"],
                format_short_by_minutes(row["short_by_minutes"]),
            ]
        )
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


async def get_work_report(
    db: AsyncSession,
    *,
    date_from: date,
    date_to: date,
    employee_id: uuid.UUID | None = None,
) -> dict:
    if date_to < date_from:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "date_to must be on or after date_from")

    query = (
        select(DailyWorkUpdate, Employee)
        .join(Employee, Employee.id == DailyWorkUpdate.employee_id)
        .where(
            DailyWorkUpdate.work_date >= date_from,
            DailyWorkUpdate.work_date <= date_to,
            Employee.deleted_at.is_(None),
        )
    )
    if employee_id is not None:
        query = query.where(DailyWorkUpdate.employee_id == employee_id)

    result = await db.execute(
        query.order_by(DailyWorkUpdate.work_date.desc(), Employee.full_name, DailyWorkUpdate.created_at.desc())
    )
    entries = []
    for entry, employee in result.all():
        entries.append(
            {
                "id": entry.id,
                "employee_id": employee.id,
                "employee_code": employee.employee_code,
                "full_name": employee.full_name,
                "work_date": entry.work_date.isoformat(),
                "description": entry.description,
            }
        )

    return {
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "entries": entries,
    }


def build_work_report_excel(report: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Work Report"[:31]
    ws.append(["Employee Code", "Employee Name", "Date", "Description"])
    for entry in report["entries"]:
        ws.append(
            [
                entry["employee_code"],
                entry["full_name"],
                entry["work_date"],
                entry["description"],
            ]
        )
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
