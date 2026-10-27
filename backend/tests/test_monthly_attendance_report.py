import pytest

from app.models.enums import UserRole
from app.services.report_service import format_short_by_minutes
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


def test_format_short_by_minutes():
    assert format_short_by_minutes(0) == "0h 0m"
    assert format_short_by_minutes(75) == "1h 15m"
    assert format_short_by_minutes(411) == "6h 51m"


async def test_employee_cannot_view_monthly_attendance_report(client, make_user_employee, login):
    await make_user_employee("worker@t.dev", UserRole.EMPLOYEE, employee_code="W1")
    token = await login("worker@t.dev")

    res = await client.get(
        "/api/reports/attendance/monthly?year=2026&month=10",
        headers=auth_header(token),
    )
    assert res.status_code == 403


async def test_admin_can_view_and_export_monthly_attendance(client, make_user_employee, login):
    await make_user_employee("admin@t.dev", UserRole.ADMIN, employee_code="A1")
    token = await login("admin@t.dev")

    report_res = await client.get(
        "/api/reports/attendance/monthly?year=2026&month=10",
        headers=auth_header(token),
    )
    assert report_res.status_code == 200, report_res.text
    body = report_res.json()
    assert body["year"] == 2026
    assert body["month"] == 10
    assert "rows" in body

    export_res = await client.get(
        "/api/reports/attendance/monthly/export?year=2026&month=10",
        headers=auth_header(token),
    )
    assert export_res.status_code == 200, export_res.text
    assert "spreadsheetml" in export_res.headers.get("content-type", "")
    assert export_res.content[:2] == b"PK"  # xlsx zip header
