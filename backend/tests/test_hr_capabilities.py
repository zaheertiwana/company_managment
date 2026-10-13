import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_hr_can_create_project(client, make_user_employee, login):
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="H1")
    token = await login("hr@t.dev")

    res = await client.post(
        "/api/projects", headers=auth_header(token), json={"name": "HR Project", "slug": "hr-project"}
    )

    assert res.status_code == 201, res.text


async def test_hr_can_assign_task(client, make_user_employee, login):
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="H2")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("hr@t.dev")

    project_id = (
        await client.post("/api/projects", headers=auth_header(token), json={"name": "P", "slug": "p"})
    ).json()["id"]

    res = await client.post(
        "/api/tasks",
        headers=auth_header(token),
        json={"project_id": project_id, "title": "HR-assigned task", "assignee_ids": [str(worker.id)]},
    )

    assert res.status_code == 201, res.text
    assert res.json()["assigned_to"] == str(worker.id)


async def test_hr_cannot_check_in_employee_on_their_behalf(client, make_user_employee, login):
    """HR can see everyone's attendance but, like any other employee, can only check
    itself in/out — it's silently restricted to its own record, not given someone else's."""
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="H3")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W2")
    token = await login("hr@t.dev")

    res = await client.post(f"/api/attendance/check-in?employee_id={worker.id}", headers=auth_header(token))

    assert res.status_code == 200, res.text
    assert res.json()["employee_id"] != str(worker.id)


async def test_employee_cannot_check_in_someone_else(client, make_user_employee, login):
    await make_user_employee("workera@t.dev", UserRole.EMPLOYEE, employee_code="WA")
    _, worker_b = await make_user_employee("workerb@t.dev", UserRole.EMPLOYEE, employee_code="WB")
    token = await login("workera@t.dev")

    res = await client.post(f"/api/attendance/check-in?employee_id={worker_b.id}", headers=auth_header(token))

    # Non-privileged callers are silently restricted to themselves, not given someone else's record.
    assert res.status_code == 200
    assert res.json()["employee_id"] != str(worker_b.id)


async def test_hr_can_log_daily_work_for_employee(client, make_user_employee, login):
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="H4")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W3")
    token = await login("hr@t.dev")

    project_id = (
        await client.post("/api/projects", headers=auth_header(token), json={"name": "P", "slug": "p"})
    ).json()["id"]

    res = await client.post(
        "/api/daily-work",
        headers=auth_header(token),
        json={
            "project_id": project_id,
            "employee_id": str(worker.id),
            "work_date": "2026-09-03",
            "description": "Logged by HR",
            "hours_worked": 3,
        },
    )

    assert res.status_code == 201, res.text
    assert res.json()["employee_id"] == str(worker.id)


async def test_employee_cannot_log_daily_work_for_someone_else(client, make_user_employee, login):
    await make_user_employee("workera@t.dev", UserRole.EMPLOYEE, employee_code="WA2")
    _, worker_b = await make_user_employee("workerb@t.dev", UserRole.EMPLOYEE, employee_code="WB2")
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    admin_token = await login("admin@t.dev")
    project_id = (
        await client.post("/api/projects", headers=auth_header(admin_token), json={"name": "P", "slug": "p"})
    ).json()["id"]

    token_a = await login("workera@t.dev")
    res = await client.post(
        "/api/daily-work",
        headers=auth_header(token_a),
        json={
            "project_id": project_id,
            "employee_id": str(worker_b.id),
            "work_date": "2026-09-03",
            "description": "Trying to spoof",
            "hours_worked": 1,
        },
    )

    assert res.status_code == 403
