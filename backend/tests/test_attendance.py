import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_check_in_then_check_out(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    in_res = await client.post("/api/attendance/check-in", headers=auth_header(token))
    assert in_res.status_code == 200
    assert in_res.json()["check_in_time"] is not None
    assert in_res.json()["check_out_time"] is None

    out_res = await client.post("/api/attendance/check-out", headers=auth_header(token))
    assert out_res.status_code == 200
    assert out_res.json()["check_out_time"] is not None
    assert out_res.json()["total_minutes"] is not None


async def test_duplicate_check_in_rejected(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W2")
    token = await login("worker@t.dev")

    first = await client.post("/api/attendance/check-in", headers=auth_header(token))
    assert first.status_code == 200

    second = await client.post("/api/attendance/check-in", headers=auth_header(token))
    assert second.status_code == 409


async def test_check_out_before_check_in_rejected(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W3")
    token = await login("worker@t.dev")

    res = await client.post("/api/attendance/check-out", headers=auth_header(token))

    assert res.status_code == 400


async def test_employee_cannot_see_others_attendance(client, make_user_employee, login):
    await make_user_employee("workera@t.dev", UserRole.EMPLOYEE, employee_code="WA")
    await make_user_employee("workerb@t.dev", UserRole.EMPLOYEE, employee_code="WB")
    token_a = await login("workera@t.dev")
    token_b = await login("workerb@t.dev")

    await client.post("/api/attendance/check-in", headers=auth_header(token_a))

    b_view = await client.get("/api/attendance", headers=auth_header(token_b))
    assert b_view.status_code == 200
    assert b_view.json() == []
