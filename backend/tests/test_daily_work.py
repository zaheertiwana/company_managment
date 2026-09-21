import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_submit_daily_work(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    admin_token = await login("admin@t.dev")
    project_res = await client.post(
        "/api/projects", headers=auth_header(admin_token), json={"name": "P", "slug": "p"}
    )
    project_id = project_res.json()["id"]

    res = await client.post(
        "/api/daily-work",
        headers=auth_header(admin_token),
        json={
            "project_id": project_id,
            "work_date": "2026-09-03",
            "description": "Did some work",
            "hours_worked": 4.5,
            "status": "COMPLETED",
            "progress_percentage": 100,
        },
    )

    assert res.status_code == 201, res.text
    assert res.json()["hours_worked"] == 4.5


async def test_daily_work_rejects_task_from_different_project(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A2")
    admin_token = await login("admin@t.dev")

    project_a = (
        await client.post("/api/projects", headers=auth_header(admin_token), json={"name": "A", "slug": "a"})
    ).json()["id"]
    project_b = (
        await client.post("/api/projects", headers=auth_header(admin_token), json={"name": "B", "slug": "b"})
    ).json()["id"]
    task_in_b = (
        await client.post(
            "/api/tasks", headers=auth_header(admin_token), json={"project_id": project_b, "title": "T"}
        )
    ).json()["id"]

    res = await client.post(
        "/api/daily-work",
        headers=auth_header(admin_token),
        json={
            "project_id": project_a,
            "task_id": task_in_b,
            "work_date": "2026-09-03",
            "description": "Mismatched",
            "hours_worked": 1,
        },
    )

    assert res.status_code == 400
