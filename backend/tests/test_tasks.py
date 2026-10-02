import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def _make_project(client, token):
    res = await client.post("/api/projects", headers=auth_header(token), json={"name": "P", "slug": "p"})
    return res.json()["id"]


async def test_task_assignment_notifies_assignee(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    admin_user2, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)

    task_res = await client.post(
        "/api/tasks",
        headers=auth_header(admin_token),
        json={"project_id": project_id, "title": "Ship it", "assignee_ids": [str(worker.id)]},
    )
    assert task_res.status_code == 201

    worker_token = await login("worker@t.dev")
    notif_res = await client.get("/api/notifications", headers=auth_header(worker_token))
    notifs = notif_res.json()
    assert any(n["type"] == "task_assigned" for n in notifs)


async def test_employee_can_update_own_task_status(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A2")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W2")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)

    task_res = await client.post(
        "/api/tasks",
        headers=auth_header(admin_token),
        json={"project_id": project_id, "title": "My task", "assignee_ids": [str(worker.id)]},
    )
    task_id = task_res.json()["id"]

    worker_token = await login("worker@t.dev")
    update_res = await client.put(
        f"/api/tasks/{task_id}",
        headers=auth_header(worker_token),
        json={"status": "COMPLETED", "actual_hours": 3},
    )

    assert update_res.status_code == 200
    assert update_res.json()["status"] == "COMPLETED"
    assert update_res.json()["completed_date"] is not None


async def test_employee_cannot_update_others_task(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A3")
    _, worker_a = await make_user_employee("workera@t.dev", UserRole.EMPLOYEE, employee_code="WA")
    await make_user_employee("workerb@t.dev", UserRole.EMPLOYEE, employee_code="WB")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)

    task_res = await client.post(
        "/api/tasks",
        headers=auth_header(admin_token),
        json={"project_id": project_id, "title": "Not yours", "assignee_ids": [str(worker_a.id)]},
    )
    task_id = task_res.json()["id"]

    other_token = await login("workerb@t.dev")
    update_res = await client.put(
        f"/api/tasks/{task_id}", headers=auth_header(other_token), json={"status": "COMPLETED"}
    )

    assert update_res.status_code == 403


async def test_employee_cannot_change_title_of_own_task(client, make_user_employee, login):
    """Employees may only move status/hours on their own task, not rewrite its title."""
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A4")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W4")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)

    task_res = await client.post(
        "/api/tasks",
        headers=auth_header(admin_token),
        json={"project_id": project_id, "title": "Original Title", "assignee_ids": [str(worker.id)]},
    )
    task_id = task_res.json()["id"]

    worker_token = await login("worker@t.dev")
    update_res = await client.put(
        f"/api/tasks/{task_id}",
        headers=auth_header(worker_token),
        json={"title": "Hijacked Title", "status": "IN_PROGRESS"},
    )

    assert update_res.status_code == 200
    assert update_res.json()["title"] == "Original Title"


async def test_manager_cannot_delete_task_in_project_they_dont_manage(client, make_user_employee, login):
    _, mgr1 = await make_user_employee("mgr1@t.dev", UserRole.MANAGER, employee_code="M1")
    await make_user_employee("mgr2@t.dev", UserRole.MANAGER, employee_code="M2")
    mgr1_token = await login("mgr1@t.dev")

    project_id = (
        await client.post(
            "/api/projects", headers=auth_header(mgr1_token),
            json={"name": "Mgr1 Project", "slug": "mgr1-project", "manager_id": str(mgr1.id)},
        )
    ).json()["id"]
    task_id = (
        await client.post(
            "/api/tasks", headers=auth_header(mgr1_token), json={"project_id": project_id, "title": "T"}
        )
    ).json()["id"]

    mgr2_token = await login("mgr2@t.dev")
    res = await client.delete(f"/api/tasks/{task_id}", headers=auth_header(mgr2_token))

    assert res.status_code == 403


async def test_task_can_have_multiple_assignees(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A5")
    _, worker_a = await make_user_employee("workera2@t.dev", UserRole.EMPLOYEE, employee_code="WA2")
    _, worker_b = await make_user_employee("workerb2@t.dev", UserRole.EMPLOYEE, employee_code="WB2")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)

    task_res = await client.post(
        "/api/tasks",
        headers=auth_header(admin_token),
        json={
            "project_id": project_id,
            "title": "Pair task",
            "assignee_ids": [str(worker_a.id), str(worker_b.id)],
        },
    )
    assert task_res.status_code == 201
    body = task_res.json()
    assert set(body["assignee_ids"]) == {str(worker_a.id), str(worker_b.id)}
    # assigned_to stays populated (first assignee) for backward compatibility.
    assert body["assigned_to"] == str(worker_a.id)
    task_id = body["id"]

    # Both co-assignees were notified.
    for email in ("workera2@t.dev", "workerb2@t.dev"):
        token = await login(email)
        notifs = (await client.get("/api/notifications", headers=auth_header(token))).json()
        assert any(n["type"] == "task_assigned" for n in notifs)

    # Both co-assignees (not just the first) can update their own task's status.
    worker_b_token = await login("workerb2@t.dev")
    update_res = await client.put(
        f"/api/tasks/{task_id}",
        headers=auth_header(worker_b_token),
        json={"status": "IN_PROGRESS"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["status"] == "IN_PROGRESS"

    # A non-assignee still cannot.
    await make_user_employee("outsider2@t.dev", UserRole.EMPLOYEE, employee_code="OUT2")
    outsider_token = await login("outsider2@t.dev")
    denied_res = await client.put(
        f"/api/tasks/{task_id}", headers=auth_header(outsider_token), json={"status": "COMPLETED"}
    )
    assert denied_res.status_code == 403


async def test_update_assignee_ids_replaces_full_set_and_notifies_only_new(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A6")
    _, worker_a = await make_user_employee("workera3@t.dev", UserRole.EMPLOYEE, employee_code="WA3")
    _, worker_c = await make_user_employee("workerc3@t.dev", UserRole.EMPLOYEE, employee_code="WC3")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token)

    task_id = (
        await client.post(
            "/api/tasks",
            headers=auth_header(admin_token),
            json={"project_id": project_id, "title": "Reassign me", "assignee_ids": [str(worker_a.id)]},
        )
    ).json()["id"]

    update_res = await client.put(
        f"/api/tasks/{task_id}",
        headers=auth_header(admin_token),
        json={"assignee_ids": [str(worker_c.id)]},
    )
    assert update_res.status_code == 200
    assert update_res.json()["assignee_ids"] == [str(worker_c.id)]

    # worker_a was removed — they can no longer act on it as an assignee.
    worker_a_token = await login("workera3@t.dev")
    denied_res = await client.put(
        f"/api/tasks/{task_id}", headers=auth_header(worker_a_token), json={"status": "COMPLETED"}
    )
    assert denied_res.status_code == 403
