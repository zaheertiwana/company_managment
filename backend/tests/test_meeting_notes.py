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


async def test_manager_sees_all_meeting_notes(client, make_user_employee, login):
    _, mgr1 = await make_user_employee("mgr1@t.dev", UserRole.MANAGER, employee_code="M1")
    await make_user_employee("mgr2@t.dev", UserRole.MANAGER, employee_code="M2")
    admin_token = await login_as_admin_for_setup(client, make_user_employee, login)

    p1 = await client.post(
        "/api/projects", headers=auth_header(admin_token),
        json={"name": "Mgr1 Project", "slug": "mgr1-project", "manager_id": str(mgr1.id)},
    )
    p1_id = p1.json()["id"]

    mgr1_token = await login("mgr1@t.dev")
    mgr2_token = await login("mgr2@t.dev")

    note1 = await client.post(
        "/api/meeting-notes", headers=auth_header(mgr1_token),
        json={"project_id": p1_id, "title": "Mgr1 project note", "meeting_date": "2026-10-05", "notes": "x"},
    )
    assert note1.status_code == 201, note1.text

    note2 = await client.post(
        "/api/meeting-notes", headers=auth_header(mgr1_token),
        json={"title": "Mgr1 standalone", "meeting_date": "2026-10-05", "notes": "x"},
    )
    assert note2.status_code == 201, note2.text

    mgr2_list = await client.get("/api/meeting-notes", headers=auth_header(mgr2_token))
    assert mgr2_list.status_code == 200
    mgr2_titles = {n["title"] for n in mgr2_list.json()}
    assert {"Mgr1 project note", "Mgr1 standalone"} <= mgr2_titles


async def test_manager_can_edit_another_managers_note(client, make_user_employee, login):
    await make_user_employee("mgr1@t.dev", UserRole.MANAGER, employee_code="M1")
    await make_user_employee("mgr2@t.dev", UserRole.MANAGER, employee_code="M2")
    mgr1_token = await login("mgr1@t.dev")
    mgr2_token = await login("mgr2@t.dev")

    note = await client.post(
        "/api/meeting-notes", headers=auth_header(mgr1_token),
        json={"title": "Mgr1 only", "meeting_date": "2026-10-05", "notes": "x"},
    )
    note_id = note.json()["id"]

    res = await client.put(
        f"/api/meeting-notes/{note_id}", headers=auth_header(mgr2_token), json={"notes": "updated"}
    )

    assert res.status_code == 200, res.text
    assert res.json()["notes"] == "updated"


async def login_as_admin_for_setup(client, make_user_employee, login) -> str:
    await make_user_employee("setupadmin@t.dev", UserRole.ADMIN, employee_code="SA1")
    return await login("setupadmin@t.dev")


async def test_inviting_attendees_notifies_them(client, make_user_employee, login):
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="H1")
    _, emp1 = await make_user_employee("emp1@t.dev", UserRole.EMPLOYEE, employee_code="E1")
    _, emp2 = await make_user_employee("emp2@t.dev", UserRole.EMPLOYEE, employee_code="E2")
    hr_token = await login("hr@t.dev")

    res = await client.post(
        "/api/meeting-notes",
        headers=auth_header(hr_token),
        json={
            "title": "Sprint planning",
            "meeting_date": "2026-11-01",
            "attendee_ids": [str(emp1.id), str(emp2.id)],
            "notes": "x",
        },
    )
    assert res.status_code == 201, res.text
    assert set(res.json()["attendee_ids"]) == {str(emp1.id), str(emp2.id)}

    for email in ("emp1@t.dev", "emp2@t.dev"):
        token = await login(email)
        notifs = (await client.get("/api/notifications", headers=auth_header(token))).json()
        assert any(n["type"] == "meeting_scheduled" for n in notifs), f"{email} was not notified"


async def test_updating_attendee_ids_notifies_only_newly_added(client, make_user_employee, login):
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="H2")
    _, emp1 = await make_user_employee("emp3@t.dev", UserRole.EMPLOYEE, employee_code="E3")
    _, emp2 = await make_user_employee("emp4@t.dev", UserRole.EMPLOYEE, employee_code="E4")
    hr_token = await login("hr@t.dev")

    note_id = (
        await client.post(
            "/api/meeting-notes",
            headers=auth_header(hr_token),
            json={
                "title": "Design review",
                "meeting_date": "2026-11-02",
                "attendee_ids": [str(emp1.id)],
                "notes": "x",
            },
        )
    ).json()["id"]

    update_res = await client.put(
        f"/api/meeting-notes/{note_id}",
        headers=auth_header(hr_token),
        json={"attendee_ids": [str(emp1.id), str(emp2.id)]},
    )
    assert update_res.status_code == 200
    assert set(update_res.json()["attendee_ids"]) == {str(emp1.id), str(emp2.id)}

    # emp2 is newly added -> notified now.
    emp2_token = await login("emp4@t.dev")
    emp2_notifs = (await client.get("/api/notifications", headers=auth_header(emp2_token))).json()
    meeting_notifs = [n for n in emp2_notifs if n["type"] == "meeting_scheduled"]
    assert len(meeting_notifs) == 1
