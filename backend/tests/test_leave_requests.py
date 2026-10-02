import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_creating_leave_request_notifies_admin_and_hr(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    await make_user_employee("hr@t.dev", UserRole.HR, employee_code="H1")
    await make_user_employee("mgr@t.dev", UserRole.MANAGER, employee_code="M1")
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1", full_name="Worker One")
    worker_token = await login("worker@t.dev")

    res = await client.post(
        "/api/leave-requests",
        headers=auth_header(worker_token),
        json={"leave_type": "CASUAL", "start_date": "2026-11-01", "end_date": "2026-11-02"},
    )
    assert res.status_code == 201, res.text

    for email in ("admin@t.dev", "hr@t.dev"):
        token = await login(email)
        notifs = (await client.get("/api/notifications", headers=auth_header(token))).json()
        assert any(n["type"] == "leave_requested" for n in notifs), f"{email} was not notified"

    # A manager is neither Admin nor HR — should not be notified by this feature.
    mgr_token = await login("mgr@t.dev")
    mgr_notifs = (await client.get("/api/notifications", headers=auth_header(mgr_token))).json()
    assert not any(n["type"] == "leave_requested" for n in mgr_notifs)
