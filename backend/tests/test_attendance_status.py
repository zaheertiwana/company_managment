from datetime import date, datetime

from app.models.enums import AttendanceStatus
from app.models.attendance import Attendance
from app.services.attendance_service import (
    BUSINESS_TZ,
    MIN_FULL_DAY_MINUTES,
    SHIFT_MINUTES,
    _initial_status_for_checkin,
    _recompute_total_minutes,
    _worked_full_day,
    derive_attendance_status,
    is_working_day,
    latest_absence_eligible_date,
    recompute_attendance_derived_fields,
    skipped_minutes_for_shift,
    status_after_checkout,
)


def test_shift_is_seven_hours_from_10_to_17():
    assert SHIFT_MINUTES == 7 * 60
    assert MIN_FULL_DAY_MINUTES == 5 * 60


def _at(hour: int, minute: int) -> datetime:
    return datetime(2026, 1, 5, hour, minute, tzinfo=BUSINESS_TZ)


def test_checkin_before_1pm_is_present():
    assert _initial_status_for_checkin(_at(10, 0)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(11, 15)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(12, 59)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(9, 45)) == AttendanceStatus.PRESENT


def test_checkin_at_or_after_1pm_is_half_day_until_checkout():
    assert _initial_status_for_checkin(_at(13, 0)) == AttendanceStatus.HALF_DAY
    assert _initial_status_for_checkin(_at(14, 4)) == AttendanceStatus.HALF_DAY
    assert _initial_status_for_checkin(_at(16, 0)) == AttendanceStatus.HALF_DAY


def test_full_day_requires_at_least_five_hours():
    assert _worked_full_day(5 * 60) is True
    assert _worked_full_day(5 * 60 - 1) is False
    assert _worked_full_day(4 * 60) is False


def test_checkout_half_day_only_when_under_five_hours():
    assert status_after_checkout(AttendanceStatus.PRESENT, 7 * 60) == AttendanceStatus.PRESENT
    assert status_after_checkout(AttendanceStatus.PRESENT, 5 * 60) == AttendanceStatus.PRESENT
    assert status_after_checkout(AttendanceStatus.PRESENT, 4 * 60) == AttendanceStatus.HALF_DAY
    assert status_after_checkout(AttendanceStatus.HALF_DAY, 5 * 60 + 43) == AttendanceStatus.PRESENT
    assert status_after_checkout(AttendanceStatus.HALF_DAY, 4 * 60 + 59) == AttendanceStatus.HALF_DAY


def test_skipped_minutes_against_seven_hour_shift():
    assert skipped_minutes_for_shift(None) is None
    assert skipped_minutes_for_shift(7 * 60) is None
    assert skipped_minutes_for_shift(8 * 60) is None
    assert skipped_minutes_for_shift(6 * 60) == 60
    assert skipped_minutes_for_shift(5 * 60 + 30) == 90


def test_recompute_total_clears_when_checkout_removed():
    row = Attendance(
        check_in_time=_at(10, 0),
        check_out_time=_at(10, 9),
        total_minutes=9,
    )
    row.check_out_time = None
    _recompute_total_minutes(row)
    assert row.total_minutes is None
    assert skipped_minutes_for_shift(row.total_minutes) is None


def test_derive_status_from_checkin_and_checkout():
    assert derive_attendance_status(_at(10, 0), None, None) == AttendanceStatus.PRESENT
    assert derive_attendance_status(_at(11, 15), None, None) == AttendanceStatus.PRESENT
    assert derive_attendance_status(_at(14, 4), None, None) == AttendanceStatus.HALF_DAY
    assert derive_attendance_status(_at(10, 0), _at(12, 0), 120) == AttendanceStatus.HALF_DAY
    assert derive_attendance_status(_at(11, 15), _at(18, 15), 7 * 60) == AttendanceStatus.PRESENT
    assert derive_attendance_status(_at(14, 4), _at(19, 47), 5 * 60 + 43) == AttendanceStatus.PRESENT
    assert derive_attendance_status(None, None, None) == AttendanceStatus.ABSENT
    assert (
        derive_attendance_status(None, None, None, preserve_leave=True) == AttendanceStatus.LEAVE
    )


def test_recompute_derived_fields_clears_legacy_late_status():
    row = Attendance(
        check_in_time=_at(11, 15),
        check_out_time=_at(18, 15),
        total_minutes=7 * 60,
        status=AttendanceStatus.LATE,
    )
    recompute_attendance_derived_fields(row)
    assert row.status == AttendanceStatus.PRESENT


def test_working_days_are_monday_to_friday():
    assert is_working_day(date(2026, 10, 19)) is True
    assert is_working_day(date(2026, 10, 23)) is True
    assert is_working_day(date(2026, 10, 24)) is False
    assert is_working_day(date(2026, 10, 25)) is False


def test_latest_absence_eligible_date_skips_weekend():
    # Saturday morning → Friday is last closed weekday
    sat = datetime(2026, 10, 24, 10, 0, tzinfo=BUSINESS_TZ)
    assert latest_absence_eligible_date(sat) == date(2026, 10, 23)
