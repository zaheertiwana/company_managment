import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_admin_can_create_standalone_note(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    token = await login("admin@t.dev")

    res = await client.post(
        "/api/meeting-notes",
        headers=auth_header(token),
        json={"title": "Weekly sync", "meeting_date": "2026-10-05", "notes": "Discussed roadmap."},
    )

    assert res.status_code == 201, res.text
    assert res.json()["project_id"] is None


async def test_admin_can_create_project_linked_note(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    token = await login("admin@t.dev")

    project_res = await client.post(
        "/api/projects", headers=auth_header(token), json={"name": "P1", "slug": "p1"}
    )
    project_id = project_res.json()["id"]

    res = await client.post(
        "/api/meeting-notes",
        headers=auth_header(token),
        json={
            "project_id": project_id,
            "title": "Client kickoff",
            "meeting_date": "2026-10-05",
            "attendees": "Client, PM",
            "notes": "Agreed on scope.",
        },
    )

    assert res.status_code == 201, res.text
    assert res.json()["project_id"] == project_id


async def test_employee_cannot_access_meeting_notes(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    list_res = await client.get("/api/meeting-notes", headers=auth_header(token))
    create_res = await client.post(
        "/api/meeting-notes",
        headers=auth_header(token),
        json={"title": "Sneaky", "meeting_date": "2026-10-05", "notes": "x"},
    )

    assert list_res.status_code == 403
    assert create_res.status_code == 403


async def test_manager_sees_only_own_projects_and_own_standalone_notes(client, make_user_employee, login):
    _, mgr1 = await make_user_employee("mgr1@t.dev", UserRole.MANAGER, employee_code="M1")
    await make_user_employee("mgr2@t.dev", UserRole.MANAGER, employee_code="M2")
    admin_token = await login_as_admin_for_setup(client, make_user_employee, login)

    # mgr1's project
    p1 = await client.post(
        "/api/projects", headers=auth_header(admin_token),
        json={"name": "Mgr1 Project", "slug": "mgr1-project", "manager_id": str(mgr1.id)},
    )
    p1_id = p1.json()["id"]

    mgr1_token = await login("mgr1@t.dev")
    mgr2_token = await login("mgr2@t.dev")

    # Note on mgr1's own project
    note1 = await client.post(
        "/api/meeting-notes", headers=auth_header(mgr1_token),
        json={"project_id": p1_id, "title": "Mgr1 project note", "meeting_date": "2026-10-05", "notes": "x"},
    )
    assert note1.status_code == 201, note1.text

    # mgr1's own standalone note
    note2 = await client.post(
        "/api/meeting-notes", headers=auth_header(mgr1_token),
        json={"title": "Mgr1 standalone", "meeting_date": "2026-10-05", "notes": "x"},
    )
    assert note2.status_code == 201, note2.text

    # mgr2 cannot create a note on mgr1's project (not their project -> write scope OWN, but creation
    # itself is always allowed since there's no target-ownership check on create; the restriction is on
    # read/edit of *existing* notes not belonging to them)
    mgr2_list = await client.get("/api/meeting-notes", headers=auth_header(mgr2_token))
    assert mgr2_list.status_code == 200
    mgr2_titles = {n["title"] for n in mgr2_list.json()}
    assert "Mgr1 project note" not in mgr2_titles
    assert "Mgr1 standalone" not in mgr2_titles

    mgr1_list = await client.get("/api/meeting-notes", headers=auth_header(mgr1_token))
    mgr1_titles = {n["title"] for n in mgr1_list.json()}
    assert {"Mgr1 project note", "Mgr1 standalone"} <= mgr1_titles


async def test_manager_cannot_edit_another_managers_note(client, make_user_employee, login):
    _, mgr1 = await make_user_employee("mgr1@t.dev", UserRole.MANAGER, employee_code="M1")
    await make_user_employee("mgr2@t.dev", UserRole.MANAGER, employee_code="M2")
    mgr1_token = await login("mgr1@t.dev")
    mgr2_token = await login("mgr2@t.dev")

    note = await client.post(
        "/api/meeting-notes", headers=auth_header(mgr1_token),
        json={"title": "Mgr1 only", "meeting_date": "2026-10-05", "notes": "x"},
    )
    note_id = note.json()["id"]

    res = await client.put(
        f"/api/meeting-notes/{note_id}", headers=auth_header(mgr2_token), json={"notes": "hijacked"}
    )

    assert res.status_code == 403


async def login_as_admin_for_setup(client, make_user_employee, login) -> str:
    await make_user_employee("setupadmin@t.dev", UserRole.ADMIN, employee_code="SA1")
    return await login("setupadmin@t.dev")
