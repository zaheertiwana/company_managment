import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_submit_daily_work(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    res = await client.post(
        "/api/daily-work",
        headers=auth_header(token),
        json={
            "work_date": "2026-09-03",
            "description": "Did some work",
        },
    )

    assert res.status_code == 201, res.text
    assert res.json()["description"] == "Did some work"
    assert res.json()["work_date"] == "2026-09-03"
    assert res.json()["project_id"] is None
    assert float(res.json()["hours_worked"]) == 0


async def test_admin_cannot_submit_daily_work(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    token = await login("admin@t.dev")

    res = await client.post(
        "/api/daily-work",
        headers=auth_header(token),
        json={"work_date": "2026-09-03", "description": "Nope"},
    )

    assert res.status_code == 403
