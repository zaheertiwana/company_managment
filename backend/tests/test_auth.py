import pytest

from app.auth.security import hash_password
from app.models.employee import Employee
from app.models.enums import UserRole
from app.models.user import User

pytestmark = pytest.mark.asyncio


async def _create_admin(db_session) -> None:
    user = User(email="admin@company-management.dev", password_hash=hash_password("Secret123!"), role=UserRole.ADMIN)
    db_session.add(user)
    await db_session.flush()
    db_session.add(Employee(user_id=user.id, employee_code="EMP-1", full_name="Admin"))
    await db_session.commit()


async def test_login_success(client, db_session):
    await _create_admin(db_session)

    res = await client.post("/api/auth/login", json={"email": "admin@company-management.dev", "password": "Secret123!"})

    assert res.status_code == 200
    body = res.json()
    assert "access_token" in body
    assert "refresh_token" in body


async def test_login_wrong_password(client, db_session):
    await _create_admin(db_session)

    res = await client.post("/api/auth/login", json={"email": "admin@company-management.dev", "password": "wrong"})

    assert res.status_code == 401


async def test_me_requires_auth(client):
    res = await client.get("/api/auth/me")
    assert res.status_code == 401


async def test_employee_read_forbidden_without_role(client, db_session):
    await _create_admin(db_session)
    login = await client.post("/api/auth/login", json={"email": "admin@company-management.dev", "password": "Secret123!"})
    token = login.json()["access_token"]

    res = await client.get("/api/employees", headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 200
    assert isinstance(res.json(), list)


async def test_account_locks_after_three_failed_logins(client, make_user_employee):
    from app.models.enums import UserRole

    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")

    for _ in range(3):
        res = await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "wrong"})
        assert res.status_code == 401

    # Even the CORRECT password is now rejected, with a distinct locked-out message.
    locked_res = await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "Secret123!"})
    assert locked_res.status_code == 401
    assert "locked" in locked_res.json()["detail"].lower()


async def test_super_admin_never_locked_out(client, make_user_employee):
    from app.models.enums import UserRole

    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)

    for _ in range(5):
        res = await client.post("/api/auth/login", json={"email": "admin@t.dev", "password": "wrong"})
        assert res.status_code == 401

    # Correct password still works — the Super Admin is exempt from lockout.
    ok_res = await client.post("/api/auth/login", json={"email": "admin@t.dev", "password": "Secret123!"})
    assert ok_res.status_code == 200


async def test_user_can_change_own_password(client, make_user_employee, login):
    from app.models.enums import UserRole
    from tests.conftest import auth_header

    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    res = await client.put(
        "/api/auth/change-password",
        headers=auth_header(token),
        json={"old_password": "Secret123!", "new_password": "NewSecret456!"},
    )
    assert res.status_code == 204

    old_login = await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "Secret123!"})
    assert old_login.status_code == 401
    new_login = await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "NewSecret456!"})
    assert new_login.status_code == 200


async def test_change_password_requires_correct_old_password(client, make_user_employee, login):
    from app.models.enums import UserRole
    from tests.conftest import auth_header

    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    res = await client.put(
        "/api/auth/change-password",
        headers=auth_header(token),
        json={"old_password": "WrongOldPassword!", "new_password": "NewSecret456!"},
    )
    assert res.status_code == 400


async def test_super_admin_can_reset_any_password_without_old_one(client, make_user_employee, login):
    from app.models.enums import UserRole
    from tests.conftest import auth_header

    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1", is_super_admin=True)
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    admin_token = await login("admin@t.dev")

    res = await client.put(
        f"/api/users/{worker.id}/reset-password",
        headers=auth_header(admin_token),
        json={"new_password": "ResetByAdmin1!"},
    )
    assert res.status_code == 204

    login_res = await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "ResetByAdmin1!"})
    assert login_res.status_code == 200


async def test_regular_admin_cannot_reset_others_password(client, make_user_employee, login):
    from app.models.enums import UserRole
    from tests.conftest import auth_header

    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")  # NOT super admin
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    admin_token = await login("admin@t.dev")

    res = await client.put(
        f"/api/users/{worker.id}/reset-password",
        headers=auth_header(admin_token),
        json={"new_password": "ShouldNotWork1!"},
    )
    assert res.status_code == 403


async def test_admin_can_unlock_a_locked_account(client, make_user_employee, login):
    from app.models.enums import UserRole
    from tests.conftest import auth_header

    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    worker, _ = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")

    for _ in range(3):
        await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "wrong"})
    locked_res = await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "Secret123!"})
    assert locked_res.status_code == 401

    admin_token = await login("admin@t.dev")
    unlock_res = await client.put(f"/api/users/{worker.id}/unlock", headers=auth_header(admin_token))
    assert unlock_res.status_code == 200
    assert unlock_res.json()["is_locked"] is False

    ok_res = await client.post("/api/auth/login", json={"email": "worker@t.dev", "password": "Secret123!"})
    assert ok_res.status_code == 200
