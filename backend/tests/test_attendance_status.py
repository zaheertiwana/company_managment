from datetime import datetime

from app.models.enums import AttendanceStatus
from app.services.attendance_service import BUSINESS_TZ, _initial_status_for_checkin


def _at(hour: int, minute: int) -> datetime:
    return datetime(2026, 1, 5, hour, minute, tzinfo=BUSINESS_TZ)


def test_checkin_on_time_is_present():
    assert _initial_status_for_checkin(_at(9, 0)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(9, 29)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(8, 45)) == AttendanceStatus.PRESENT


def test_checkin_30_or_more_minutes_late_is_late():
    assert _initial_status_for_checkin(_at(9, 30)) == AttendanceStatus.LATE
    assert _initial_status_for_checkin(_at(11, 0)) == AttendanceStatus.LATE
    assert _initial_status_for_checkin(_at(11, 59)) == AttendanceStatus.LATE


def test_checkin_3_or_more_hours_late_is_half_day():
    assert _initial_status_for_checkin(_at(12, 0)) == AttendanceStatus.HALF_DAY
    assert _initial_status_for_checkin(_at(15, 0)) == AttendanceStatus.HALF_DAY
