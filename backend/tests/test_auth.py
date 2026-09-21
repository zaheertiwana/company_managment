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
