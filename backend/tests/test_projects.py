import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_admin_can_create_project(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="E1")
    token = await login("admin@t.dev")

    res = await client.post(
        "/api/projects",
        headers=auth_header(token),
        json={"name": "Test Project", "slug": "test-project"},
    )

    assert res.status_code == 201, res.text
    assert res.json()["status"] == "UPCOMING"


async def test_employee_cannot_create_project(client, make_user_employee, login):
    await make_user_employee("emp@t.dev", UserRole.EMPLOYEE, employee_code="E2")
    token = await login("emp@t.dev")

    res = await client.post(
        "/api/projects", headers=auth_header(token), json={"name": "Nope", "slug": "nope"}
    )

    assert res.status_code == 403


async def test_manager_can_create_project_with_any_manager(client, make_user_employee, login):
    await make_user_employee("mgr1@t.dev", UserRole.MANAGER, employee_code="M1")
    _, mgr2 = await make_user_employee("mgr2@t.dev", UserRole.MANAGER, employee_code="M2")
    token = await login("mgr1@t.dev")

    res = await client.post(
        "/api/projects",
        headers=auth_header(token),
        json={"name": "Company Project", "slug": "company-project", "manager_id": str(mgr2.id)},
    )

    assert res.status_code == 201, res.text
    assert res.json()["manager_id"] == str(mgr2.id)


async def test_manager_can_create_project(client, make_user_employee, login):
    await make_user_employee("mgr3@t.dev", UserRole.MANAGER, employee_code="M3")
    token = await login("mgr3@t.dev")

    res = await client.post(
        "/api/projects",
        headers=auth_header(token),
        json={"name": "My Project", "slug": "my-project"},
    )

    assert res.status_code == 201, res.text
    assert res.json()["progress_percentage"] == 0


async def test_project_history_reflects_members_and_tasks(client, make_user_employee, login):
    admin_user, admin_emp = await make_user_employee("admin2@t.dev", UserRole.ADMIN, employee_code="E3")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="E4")
    token = await login("admin2@t.dev")

    project_res = await client.post(
        "/api/projects",
        headers=auth_header(token),
        json={"name": "History Co", "slug": "history-co", "manager_id": str(admin_emp.id)},
    )
    project_id = project_res.json()["id"]

    member_res = await client.post(
        f"/api/projects/{project_id}/members",
        headers=auth_header(token),
        json={"employee_id": str(worker.id), "role_on_project": "Developer"},
    )
    assert member_res.status_code == 201

    task_res = await client.post(
        "/api/tasks",
        headers=auth_header(token),
        json={"project_id": project_id, "title": "Do the thing", "assignee_ids": [str(worker.id)]},
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    await client.put(
        f"/api/tasks/{task_id}",
        headers=auth_header(token),
        json={"status": "COMPLETED"},
    )

    history_res = await client.get(f"/api/projects/{project_id}/history", headers=auth_header(token))
    history = history_res.json()

    assert history["task_count"] == 1
    assert history["completed_task_count"] == 1
    assert len(history["members"]) == 1
    assert history["members"][0]["employee_id"] == str(worker.id)
    # timeline should record creation, member add, and (implicitly via task update elsewhere) at least these two
    event_types = {e["event_type"] for e in history["timeline"]}
    assert "created" in event_types
    assert "member_added" in event_types
