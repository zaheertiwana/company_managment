import uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.attendance import Attendance
from app.models.client import Client
from app.models.daily_work import DailyWorkUpdate
from app.models.employee import Employee
from app.models.enums import AttendanceStatus, EmploymentStatus, ProjectStatus, TaskStatus
from app.models.project import Project, ProjectMember
from app.models.service import Service
from app.models.task import Task
from app.models.task_assignee import TaskAssignee

BUSINESS_TZ = ZoneInfo(settings.business_timezone)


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
    total_tasks = await count(select(Task.id).where(Task.deleted_at.is_(None)))
    completed_tasks = await count(
        select(Task.id).where(Task.deleted_at.is_(None), Task.status == TaskStatus.COMPLETED)
    )
    pending_tasks = await count(
        select(Task.id).where(
            Task.deleted_at.is_(None),
            Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.REVIEW, TaskStatus.BLOCKED]),
        )
    )
    present_today = await count(
        select(Attendance.id).where(
            Attendance.work_date == today_local,
            Attendance.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.LATE]),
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
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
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

    task_counts_result = await db.execute(
        select(Task.status, func.count(Task.id))
        .where(
            or_(
                Task.assigned_to == employee_id,
                exists().where(
                    and_(TaskAssignee.task_id == Task.id, TaskAssignee.employee_id == employee_id)
                ),
            ),
            Task.deleted_at.is_(None),
        )
        .group_by(Task.status)
    )
    task_counts = dict(task_counts_result.all())
    task_count = sum(task_counts.values())
    completed_task_count = task_counts.get(TaskStatus.COMPLETED, 0)
    pending_task_count = task_count - completed_task_count - task_counts.get(TaskStatus.CANCELLED, 0)

    hours_result = await db.execute(
        select(func.coalesce(func.sum(DailyWorkUpdate.hours_worked), 0)).where(
            DailyWorkUpdate.employee_id == employee_id
        )
    )
    total_hours = float(hours_result.scalar_one())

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
        "task_count": task_count,
        "completed_task_count": completed_task_count,
        "pending_task_count": max(pending_task_count, 0),
        "total_hours_logged": total_hours,
        "attendance_present": attendance_counts.get(AttendanceStatus.PRESENT, 0),
        "attendance_late": attendance_counts.get(AttendanceStatus.LATE, 0),
        "attendance_absent": attendance_counts.get(AttendanceStatus.ABSENT, 0),
        "attendance_half_day": attendance_counts.get(AttendanceStatus.HALF_DAY, 0),
    }
