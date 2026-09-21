import uuid

from pydantic import BaseModel


class CompanyReportOut(BaseModel):
    total_employees: int
    active_employees: int
    total_projects: int
    active_projects: int
    completed_projects: int
    upcoming_projects: int
    total_clients: int
    total_services: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    present_today: int


class EmployeeReportOut(BaseModel):
    employee_id: uuid.UUID
    full_name: str
    project_count: int
    task_count: int
    completed_task_count: int
    pending_task_count: int
    total_hours_logged: float
    attendance_present: int
    attendance_late: int
    attendance_absent: int
    attendance_half_day: int
