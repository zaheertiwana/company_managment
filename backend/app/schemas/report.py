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
    present_today: int


class EmployeeReportOut(BaseModel):
    employee_id: uuid.UUID
    full_name: str
    project_count: int
    total_hours_logged: float
    attendance_present: int
    attendance_absent: int
    attendance_half_day: int


class MonthlyAttendanceRowOut(BaseModel):
    employee_id: uuid.UUID
    employee_code: str
    full_name: str
    presents: int
    absents: int
    short_by_minutes: int


class MonthlyAttendanceReportOut(BaseModel):
    year: int
    month: int
    rows: list[MonthlyAttendanceRowOut]


class WorkReportEntryOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    employee_code: str
    full_name: str
    work_date: str
    description: str


class WorkReportOut(BaseModel):
    date_from: str
    date_to: str
    entries: list[WorkReportEntryOut]
