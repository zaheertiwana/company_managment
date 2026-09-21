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
            "employee_code": "NEW-1",
            "full_name": "New Hire",
        },
    )

    assert res.status_code == 201, res.text
    assert res.json()["employee_code"] == "NEW-1"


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
