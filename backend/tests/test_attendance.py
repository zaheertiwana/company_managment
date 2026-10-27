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
    _, worker_a_employee = await make_user_employee("workera@t.dev", UserRole.EMPLOYEE, employee_code="WA")
    await make_user_employee("workerb@t.dev", UserRole.EMPLOYEE, employee_code="WB")
    token_a = await login("workera@t.dev")
    token_b = await login("workerb@t.dev")

    await client.post("/api/attendance/check-in", headers=auth_header(token_a))

    # B's own list may include an auto-marked-absent row for B once the weekday
    # absence job has run, but must never include A's record.
    b_view = await client.get("/api/attendance", headers=auth_header(token_b))
    assert b_view.status_code == 200
    assert all(r["employee_id"] != str(worker_a_employee.id) for r in b_view.json())


async def test_hr_can_check_in_self_but_not_others(client, make_user_employee, login):
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="HR1")
    _, worker_employee = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W4")
    hr_token = await login("hr@t.dev")

    self_res = await client.post("/api/attendance/check-in", headers=auth_header(hr_token))
    assert self_res.status_code == 200

    for_other = await client.post(
        f"/api/attendance/check-in?employee_id={worker_employee.id}", headers=auth_header(hr_token)
    )
    # Silently forced onto HR's own record (already checked in) rather than acting on worker.
    assert for_other.status_code == 409

    # The worker may have an auto-marked-absent row for today once the weekday
    # absence job has run, but HR's attempt must not have actually checked them in.
    worker_today = await client.get(
        f"/api/attendance/today?employee_id={worker_employee.id}", headers=auth_header(hr_token)
    )
    assert worker_today.status_code == 200
    today_record = worker_today.json()
    assert today_record is None or today_record["check_in_time"] is None


async def test_hr_can_view_but_not_edit_others_attendance(client, make_user_employee, login):
    await make_user_employee("hr2@t.dev", UserRole.HR, employee_code="HR2")
    _, worker_employee = await make_user_employee("worker2@t.dev", UserRole.EMPLOYEE, employee_code="W5")
    worker_token = await login("worker2@t.dev")
    checkin_res = await client.post("/api/attendance/check-in", headers=auth_header(worker_token))
    attendance_id = checkin_res.json()["id"]

    hr_token = await login("hr2@t.dev")
    list_res = await client.get("/api/attendance", headers=auth_header(hr_token))
    assert list_res.status_code == 200
    assert any(r["employee_id"] == str(worker_employee.id) for r in list_res.json())

    edit_res = await client.put(
        f"/api/attendance/{attendance_id}", headers=auth_header(hr_token), json={"notes": "edited by hr"}
    )
    assert edit_res.status_code == 403
