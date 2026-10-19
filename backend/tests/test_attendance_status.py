from datetime import datetime

from app.models.enums import AttendanceStatus
from app.services.attendance_service import (
    BUSINESS_TZ,
    HALF_DAY_MINUTES,
    SHIFT_MINUTES,
    _initial_status_for_checkin,
)


def test_shift_is_seven_hours_from_10_to_17():
    assert SHIFT_MINUTES == 7 * 60
    assert HALF_DAY_MINUTES == 210


def _at(hour: int, minute: int) -> datetime:
    return datetime(2026, 1, 5, hour, minute, tzinfo=BUSINESS_TZ)


def test_checkin_on_time_is_present():
    assert _initial_status_for_checkin(_at(10, 0)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(10, 29)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(9, 45)) == AttendanceStatus.PRESENT


def test_checkin_30_or_more_minutes_late_is_late():
    assert _initial_status_for_checkin(_at(10, 30)) == AttendanceStatus.LATE
    assert _initial_status_for_checkin(_at(12, 0)) == AttendanceStatus.LATE
    assert _initial_status_for_checkin(_at(12, 59)) == AttendanceStatus.LATE


def test_checkin_3_or_more_hours_late_is_half_day():
    assert _initial_status_for_checkin(_at(13, 0)) == AttendanceStatus.HALF_DAY
    assert _initial_status_for_checkin(_at(16, 0)) == AttendanceStatus.HALF_DAY
