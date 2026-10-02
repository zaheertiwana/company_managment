import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def _make_project(client, token):
    res = await client.post("/api/projects", headers=auth_header(token), json={"name": "P", "slug": "p"})
    return res.json()["id"]


async def test_admin_can_create_milestones_with_auto_sequence(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    token = await login("admin@t.dev")
    project_id = await _make_project(client, token)

    first = await client.post(
        "/api/milestones", headers=auth_header(token), json={"project_id": project_id, "title": "Design"}
    )
    second = await client.post(
        "/api/milestones", headers=auth_header(token), json={"project_id": project_id, "title": "Build"}
    )

    assert first.status_code == 201, first.text
    assert second.status_code == 201
    assert first.json()["sequence"] == 1
    assert second.json()["sequence"] == 2
    assert first.json()["status"] == "NOT_STARTED"
    assert first.json()["task_count"] == 0


async def test_milestone_status_reflects_its_tasks(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A2")
    token = await login("admin@t.dev")
    project_id = await _make_project(client, token)

    milestone_id = (
        await client.post(
            "/api/milestones", headers=auth_header(token), json={"project_id": project_id, "title": "Design"}
        )
    ).json()["id"]

    task_id = (
        await client.post(
            "/api/tasks",
            headers=auth_header(token),
            json={"project_id": project_id, "title": "Wireframes", "milestone_id": milestone_id},
        )
    ).json()["id"]

    not_started = (
        await client.get(f"/api/milestones?project_id={project_id}", headers=auth_header(token))
    ).json()
    assert not_started[0]["status"] == "NOT_STARTED"

    await client.put(f"/api/tasks/{task_id}", headers=auth_header(token), json={"status": "IN_PROGRESS"})
    in_progress = (
        await client.get(f"/api/milestones?project_id={project_id}", headers=auth_header(token))
    ).json()
    assert in_progress[0]["status"] == "IN_PROGRESS"

    await client.put(f"/api/tasks/{task_id}", headers=auth_header(token), json={"status": "COMPLETED"})
    completed = (
        await client.get(f"/api/milestones?project_id={project_id}", headers=auth_header(token))
    ).json()
    assert completed[0]["status"] == "COMPLETED"
    assert completed[0]["completed_task_count"] == 1


async def test_sequential_gate_blocks_later_milestone_until_earlier_is_complete(
    client, make_user_employee, login
):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A3")
    token = await login("admin@t.dev")
    project_id = await _make_project(client, token)

    m1 = (
        await client.post(
            "/api/milestones", headers=auth_header(token), json={"project_id": project_id, "title": "Design"}
        )
    ).json()["id"]
    m2 = (
        await client.post(
            "/api/milestones", headers=auth_header(token), json={"project_id": project_id, "title": "Build"}
        )
    ).json()["id"]

    task1_id = (
        await client.post(
            "/api/tasks",
            headers=auth_header(token),
            json={"project_id": project_id, "title": "Wireframes", "milestone_id": m1},
        )
    ).json()["id"]
    task2_id = (
        await client.post(
            "/api/tasks",
            headers=auth_header(token),
            json={"project_id": project_id, "title": "Implement", "milestone_id": m2},
        )
    ).json()["id"]

    # Milestone 1 isn't complete yet — task under milestone 2 cannot move off TODO.
    blocked_res = await client.put(
        f"/api/tasks/{task2_id}", headers=auth_header(token), json={"status": "IN_PROGRESS"}
    )
    assert blocked_res.status_code == 400
    assert "Design" in blocked_res.json()["detail"]

    # Completing milestone 1's only task unblocks milestone 2.
    complete_res = await client.put(
        f"/api/tasks/{task1_id}", headers=auth_header(token), json={"status": "COMPLETED"}
    )
    assert complete_res.status_code == 200

    unblocked_res = await client.put(
        f"/api/tasks/{task2_id}", headers=auth_header(token), json={"status": "IN_PROGRESS"}
    )
    assert unblocked_res.status_code == 200
    assert unblocked_res.json()["status"] == "IN_PROGRESS"


async def test_employee_without_project_involvement_cannot_view_milestones(
    client, make_user_employee, login
):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A4")
    await make_user_employee("outsider@t.dev", UserRole.EMPLOYEE, employee_code="OUT")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)
    await client.post(
        "/api/milestones", headers=auth_header(admin_token), json={"project_id": project_id, "title": "Design"}
    )

    outsider_token = await login("outsider@t.dev")
    res = await client.get(f"/api/milestones?project_id={project_id}", headers=auth_header(outsider_token))

    assert res.status_code == 403


async def test_employee_assigned_to_project_task_can_view_milestones(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A5")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W5")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)
    milestone_id = (
        await client.post(
            "/api/milestones", headers=auth_header(admin_token), json={"project_id": project_id, "title": "Design"}
        )
    ).json()["id"]
    await client.post(
        "/api/tasks",
        headers=auth_header(admin_token),
        json={
            "project_id": project_id,
            "title": "Wireframes",
            "milestone_id": milestone_id,
            "assignee_ids": [str(worker.id)],
        },
    )

    worker_token = await login("worker@t.dev")
    res = await client.get(f"/api/milestones?project_id={project_id}", headers=auth_header(worker_token))

    assert res.status_code == 200
    assert len(res.json()) == 1


async def test_employee_cannot_write_milestones(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A6")
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W6")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)

    worker_token = await login("worker@t.dev")
    res = await client.post(
        "/api/milestones", headers=auth_header(worker_token), json={"project_id": project_id, "title": "Design"}
    )

    assert res.status_code == 403


async def test_manager_cannot_manage_milestones_for_project_they_dont_manage(client, make_user_employee, login):
    _, mgr1 = await make_user_employee("mgr1@t.dev", UserRole.MANAGER, employee_code="M1")
    await make_user_employee("mgr2@t.dev", UserRole.MANAGER, employee_code="M2")
    mgr1_token = await login("mgr1@t.dev")
    project_id = (
        await client.post(
            "/api/projects", headers=auth_header(mgr1_token),
            json={"name": "Mgr1 Project", "slug": "mgr1-project", "manager_id": str(mgr1.id)},
        )
    ).json()["id"]

    mgr2_token = await login("mgr2@t.dev")
    res = await client.post(
        "/api/milestones", headers=auth_header(mgr2_token), json={"project_id": project_id, "title": "Design"}
    )

    assert res.status_code == 403


async def test_deleting_milestone_unlinks_its_tasks_instead_of_deleting_them(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A7")
    token = await login("admin@t.dev")
    project_id = await _make_project(client, token)
    milestone_id = (
        await client.post(
            "/api/milestones", headers=auth_header(token), json={"project_id": project_id, "title": "Design"}
        )
    ).json()["id"]
    task_id = (
        await client.post(
            "/api/tasks",
            headers=auth_header(token),
            json={"project_id": project_id, "title": "Wireframes", "milestone_id": milestone_id},
        )
    ).json()["id"]

    del_res = await client.delete(f"/api/milestones/{milestone_id}", headers=auth_header(token))
    assert del_res.status_code == 204

    task_res = await client.get(f"/api/tasks/{task_id}", headers=auth_header(token))
    assert task_res.status_code == 200
    assert task_res.json()["milestone_id"] is None

    list_res = await client.get(f"/api/milestones?project_id={project_id}", headers=auth_header(token))
    assert list_res.json() == []
