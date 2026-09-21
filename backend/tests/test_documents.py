import io

import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def _make_project(client, token, name="P", slug="p", manager_id=None):
    payload = {"name": name, "slug": slug}
    if manager_id:
        payload["manager_id"] = manager_id
    res = await client.post("/api/projects", headers=auth_header(token), json=payload)
    return res.json()["id"]


async def test_unrelated_employee_cannot_list_project_documents(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    await make_user_employee("outsider@t.dev", UserRole.EMPLOYEE, employee_code="E1")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token, "Private Project", "private-project")

    outsider_token = await login("outsider@t.dev")
    res = await client.get(
        f"/api/documents?entity_type=project&entity_id={project_id}", headers=auth_header(outsider_token)
    )

    assert res.status_code == 403


async def test_project_member_can_list_project_documents(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A2")
    _, member = await make_user_employee("member@t.dev", UserRole.EMPLOYEE, employee_code="E2")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token, "Team Project", "team-project")
    await client.post(
        f"/api/projects/{project_id}/members", headers=auth_header(admin_token),
        json={"employee_id": str(member.id)},
    )

    member_token = await login("member@t.dev")
    res = await client.get(
        f"/api/documents?entity_type=project&entity_id={project_id}", headers=auth_header(member_token)
    )

    assert res.status_code == 200
    assert res.json() == []


async def test_unrelated_employee_cannot_upload_to_project(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A3")
    await make_user_employee("outsider@t.dev", UserRole.EMPLOYEE, employee_code="E3")
    admin_token = await login("admin@t.dev")
    project_id = await _make_project(client, admin_token, "Guarded Project", "guarded-project")

    outsider_token = await login("outsider@t.dev")
    fake_file = io.BytesIO(b"not a real image")
    res = await client.post(
        "/api/documents/upload",
        headers=auth_header(outsider_token),
        data={"entity_type": "project", "entity_id": project_id, "is_public": "false"},
        files={"file": ("test.png", fake_file, "image/png")},
    )

    assert res.status_code == 403
