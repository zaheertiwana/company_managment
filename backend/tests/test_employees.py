import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_admin_can_create_employee(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    token = await login("admin@t.dev")

    res = await client.post(
        "/api/employees",
        headers=auth_header(token),
        json={
            "email": "newhire@t.dev",
            "password": "Secret123!",
            "full_name": "New Hire",
        },
    )

    assert res.status_code == 201, res.text
    assert res.json()["employee_code"] == "EMP-0001"
    assert res.json()["email"] == "newhire@t.dev"


async def test_employee_cannot_create_employee(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    res = await client.post(
        "/api/employees",
        headers=auth_header(token),
        json={
            "email": "sneaky@t.dev",
            "password": "Secret123!",
            "employee_code": "SNEAKY",
            "full_name": "Sneaky",
        },
    )

    assert res.status_code == 403


async def test_employee_can_only_see_own_record(client, make_user_employee, login):
    _, worker_a = await make_user_employee("workera@t.dev", UserRole.EMPLOYEE, employee_code="WA")
    await make_user_employee("workerb@t.dev", UserRole.EMPLOYEE, employee_code="WB")
    token_a = await login("workera@t.dev")

    res = await client.get("/api/employees", headers=auth_header(token_a))

    assert res.status_code == 200
    ids = [e["id"] for e in res.json()]
    assert ids == [str(worker_a.id)]


async def test_manager_can_list_employees_but_cannot_edit(client, make_user_employee, login):
    await make_user_employee("mgr@t.dev", UserRole.MANAGER, employee_code="M1")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("mgr@t.dev")

    list_res = await client.get("/api/employees", headers=auth_header(token))
    assert list_res.status_code == 200
    assert str(worker.id) in [e["id"] for e in list_res.json()]

    edit_res = await client.put(
        f"/api/employees/{worker.id}",
        headers=auth_header(token),
        json={"joining_date": "2026-01-15", "full_name": "Changed"},
    )
    assert edit_res.status_code == 403
