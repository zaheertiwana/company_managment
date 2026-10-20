import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_admin_can_list_users(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("admin@t.dev")

    res = await client.get("/api/users", headers=auth_header(token))

    assert res.status_code == 200
    emails = {u["email"] for u in res.json()}
    assert emails == {"admin@t.dev", "worker@t.dev"}


async def test_admin_can_change_normal_user_role(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("admin@t.dev")

    res = await client.put(
        f"/api/users/{worker.id}", headers=auth_header(token), json={"role": "MANAGER"}
    )

    assert res.status_code == 200, res.text
    assert res.json()["role"] == "MANAGER"


async def test_admin_can_delete_normal_user(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("admin@t.dev")

    res = await client.delete(f"/api/users/{worker.id}", headers=auth_header(token))

    assert res.status_code == 204

    # Deleted (deactivated) users can no longer authenticate.
    login_res = await client.post(
        "/api/auth/login", json={"email": "worker@t.dev", "password": "Secret123!"}
    )
    assert login_res.status_code == 401

    # A deleted user actually disappears from the Users & Roles list — distinct
    # from the reversible Active/Inactive toggle, which stays visible.
    list_res = await client.get("/api/users", headers=auth_header(token))
    emails = {u["email"] for u in list_res.json()}
    assert "worker@t.dev" not in emails

    # And can no longer be found by any other user-management action either.
    unlock_res = await client.put(f"/api/users/{worker.id}/unlock", headers=auth_header(token))
    assert unlock_res.status_code == 404


async def test_deactivating_a_user_keeps_them_visible_in_the_list(client, make_user_employee, login):
    await make_user_employee("admin2@t.dev", UserRole.ADMIN, employee_code="A2", is_super_admin=True)
    worker, _ = await make_user_employee("worker2@t.dev", UserRole.EMPLOYEE, employee_code="W2")
    token = await login("admin2@t.dev")

    res = await client.put(
        f"/api/users/{worker.id}", headers=auth_header(token), json={"is_active": False}
    )
    assert res.status_code == 200

    list_res = await client.get("/api/users", headers=auth_header(token))
    emails = {u["email"] for u in list_res.json()}
    assert "worker2@t.dev" in emails


async def test_super_admin_role_cannot_be_changed(client, make_user_employee, login):
    super_admin, _ = await make_user_employee(
        "super@t.dev", UserRole.ADMIN, employee_code="S1", is_super_admin=True
    )
    await make_user_employee("other-admin@t.dev", UserRole.ADMIN, employee_code="A2")
    token = await login("other-admin@t.dev")

    res = await client.put(
        f"/api/users/{super_admin.id}", headers=auth_header(token), json={"role": "EMPLOYEE"}
    )

    assert res.status_code == 403


async def test_super_admin_cannot_be_deactivated(client, make_user_employee, login):
    super_admin, _ = await make_user_employee(
        "super@t.dev", UserRole.ADMIN, employee_code="S1", is_super_admin=True
    )
    await make_user_employee("other-admin@t.dev", UserRole.ADMIN, employee_code="A2")
    token = await login("other-admin@t.dev")

    res = await client.put(
        f"/api/users/{super_admin.id}", headers=auth_header(token), json={"is_active": False}
    )

    assert res.status_code == 403


async def test_super_admin_cannot_be_deleted(client, make_user_employee, login):
    super_admin, _ = await make_user_employee(
        "super@t.dev", UserRole.ADMIN, employee_code="S1", is_super_admin=True
    )
    await make_user_employee("other-admin@t.dev", UserRole.ADMIN, employee_code="A2")
    token = await login("other-admin@t.dev")

    res = await client.delete(f"/api/users/{super_admin.id}", headers=auth_header(token))

    assert res.status_code == 403


async def test_super_admin_cannot_delete_self(client, make_user_employee, login):
    super_admin, _ = await make_user_employee(
        "super@t.dev", UserRole.ADMIN, employee_code="S1", is_super_admin=True
    )
    token = await login("super@t.dev")

    res = await client.delete(f"/api/users/{super_admin.id}", headers=auth_header(token))

    assert res.status_code == 403


async def test_super_admin_cannot_demote_or_deactivate_self(client, make_user_employee, login):
    super_admin, _ = await make_user_employee(
        "super@t.dev", UserRole.ADMIN, employee_code="S1", is_super_admin=True
    )
    token = await login("super@t.dev")

    demote_res = await client.put(
        f"/api/users/{super_admin.id}", headers=auth_header(token), json={"role": "EMPLOYEE"}
    )
    deactivate_res = await client.put(
        f"/api/users/{super_admin.id}", headers=auth_header(token), json={"is_active": False}
    )

    assert demote_res.status_code == 403
    assert deactivate_res.status_code in (400, 403)


async def test_is_super_admin_not_settable_via_api(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("admin@t.dev")

    # is_super_admin isn't a field on UserUpdate at all, so even an admin sending it
    # directly in the request body has no effect — it's silently ignored, not applied.
    res = await client.put(
        f"/api/users/{worker.id}", headers=auth_header(token), json={"is_super_admin": True}
    )

    assert res.status_code == 200, res.text
    list_res = await client.get("/api/users", headers=auth_header(token))
    updated = next(u for u in list_res.json() if u["id"] == str(worker.id))
    assert updated["is_super_admin"] is False


async def test_admin_cannot_delete_own_account(client, make_user_employee, login):
    await make_user_employee("super@t.dev", UserRole.ADMIN, employee_code="S1", is_super_admin=True)
    admin, _ = await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    token = await login("admin@t.dev")

    res = await client.delete(f"/api/users/{admin.id}", headers=auth_header(token))

    assert res.status_code == 400


async def test_employee_cannot_access_user_crud(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    list_res = await client.get("/api/users", headers=auth_header(token))
    delete_res = await client.delete(f"/api/users/{worker.id}", headers=auth_header(token))

    assert list_res.status_code == 403
    assert delete_res.status_code == 403


async def test_admin_can_change_user_email(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("admin@t.dev")

    res = await client.put(
        f"/api/users/{worker.id}",
        headers=auth_header(token),
        json={"email": "renamed@t.dev"},
    )

    assert res.status_code == 200, res.text
    assert res.json()["email"] == "renamed@t.dev"

    login_res = await client.post(
        "/api/auth/login", json={"email": "renamed@t.dev", "password": "Secret123!"}
    )
    assert login_res.status_code == 200


async def test_admin_cannot_reuse_existing_email(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    await make_user_employee("other@t.dev", UserRole.EMPLOYEE, employee_code="W2")
    token = await login("admin@t.dev")

    res = await client.put(
        f"/api/users/{worker.id}",
        headers=auth_header(token),
        json={"email": "other@t.dev"},
    )

    assert res.status_code == 409
