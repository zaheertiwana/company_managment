import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_employee_cannot_view_work_report(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    res = await client.get("/api/reports/work?day=2026-11-26", headers=auth_header(token))
    assert res.status_code == 403


async def test_admin_can_view_and_export_work_report(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    _, worker = await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    admin_token = await login("admin@t.dev")
    worker_token = await login("worker@t.dev")

    submit = await client.post(
        "/api/daily-work",
        headers=auth_header(worker_token),
        json={"work_date": "2026-11-26", "description": "Built work report filters"},
    )
    assert submit.status_code == 201, submit.text

    day_res = await client.get(
        "/api/reports/work?day=2026-11-26",
        headers=auth_header(admin_token),
    )
    assert day_res.status_code == 200, day_res.text
    day_body = day_res.json()
    assert day_body["date_from"] == "2026-11-26"
    assert any(e["employee_id"] == str(worker.id) for e in day_body["entries"])

    month_res = await client.get(
        "/api/reports/work?year=2026&month=11",
        headers=auth_header(admin_token),
    )
    assert month_res.status_code == 200, month_res.text
    assert any(e["employee_id"] == str(worker.id) for e in month_res.json()["entries"])

    one_res = await client.get(
        f"/api/reports/work?day=2026-11-26&employee_id={worker.id}",
        headers=auth_header(admin_token),
    )
    assert one_res.status_code == 200
    assert len(one_res.json()["entries"]) >= 1
    assert all(e["employee_id"] == str(worker.id) for e in one_res.json()["entries"])

    export_res = await client.get(
        "/api/reports/work/export?day=2026-11-26",
        headers=auth_header(admin_token),
    )
    assert export_res.status_code == 200
    assert "spreadsheetml" in export_res.headers.get("content-type", "")
    assert export_res.content[:2] == b"PK"
