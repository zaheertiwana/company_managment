import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser, get_current_user
from app.auth.permissions import Scope, require_permission
from app.database import get_db
from app.schemas.employee import EmployeeCreate, EmployeeCreateOut, EmployeeOut, EmployeeUpdate
from app.schemas.project import ProjectOut
from app.services import employee_service, project_service

router = APIRouter(prefix="/api/employees", tags=["employees"])


@router.get("", response_model=list[EmployeeOut])
async def list_employees(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("employees", "read")),
) -> list[EmployeeOut]:
    employees = await employee_service.list_employees(db, current_user, scope)
    return employees


@router.post("", response_model=EmployeeCreateOut, status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("employees", "write")),
) -> EmployeeCreateOut:
    if scope != Scope.ALL:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to create employees")
    return await employee_service.create_employee(db, current_user, payload)


@router.get("/{employee_id}", response_model=EmployeeOut)
async def get_employee(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("employees", "read")),
) -> EmployeeOut:
    employee = await employee_service.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    if scope == Scope.OWN and employee.id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this employee")
    if scope == Scope.TEAM and employee.manager_id != current_user.employee_id and employee.id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this employee")
    return employee


@router.get("/{employee_id}/projects", response_model=list[ProjectOut])
async def get_employee_projects(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("employees", "read")),
) -> list[ProjectOut]:
    employee = await employee_service.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    if scope == Scope.OWN and employee.id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this employee")
    if scope == Scope.TEAM and employee.manager_id != current_user.employee_id and employee.id != current_user.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this employee")
    projects = await project_service.list_projects_for_employee(db, employee_id)
    from app.services.milestone_service import progress_for_projects

    progress_map = await progress_for_projects(db, [p.id for p in projects])
    for project in projects:
        project.progress_percentage = progress_map.get(project.id, 0)  # type: ignore[attr-defined]
    return projects


@router.put("/{employee_id}", response_model=EmployeeOut)
async def update_employee(
    employee_id: uuid.UUID,
    payload: EmployeeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("employees", "write")),
) -> EmployeeOut:
    employee = await employee_service.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    return await employee_service.update_employee(db, current_user, employee, payload)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
    scope: Scope = Depends(require_permission("employees", "write")),
) -> None:
    if scope != Scope.ALL:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to delete employees")
    employee = await employee_service.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    await employee_service.soft_delete_employee(db, current_user, employee)
