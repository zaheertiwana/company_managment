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
    late_by_minutes_for_checkin,
    minutes_late_for_checkin,
    recompute_attendance_derived_fields,
    skipped_minutes_for_shift,
    status_after_checkout,
)


def test_shift_is_seven_hours_from_10_to_17():
    assert SHIFT_MINUTES == 7 * 60
    assert MIN_FULL_DAY_MINUTES == 5 * 60


def _at(hour: int, minute: int) -> datetime:
    return datetime(2026, 1, 5, hour, minute, tzinfo=BUSINESS_TZ)


def test_checkin_on_time_is_present():
    assert _initial_status_for_checkin(_at(10, 0)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(10, 30)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(11, 0)) == AttendanceStatus.PRESENT
    assert _initial_status_for_checkin(_at(9, 45)) == AttendanceStatus.PRESENT


def test_checkin_after_11_00_is_late():
    assert _initial_status_for_checkin(_at(11, 1)) == AttendanceStatus.LATE
    assert _initial_status_for_checkin(_at(12, 0)) == AttendanceStatus.LATE
    assert _initial_status_for_checkin(_at(12, 59)) == AttendanceStatus.LATE


def test_checkin_3_or_more_hours_late_is_half_day():
    assert _initial_status_for_checkin(_at(13, 0)) == AttendanceStatus.HALF_DAY
    assert _initial_status_for_checkin(_at(16, 0)) == AttendanceStatus.HALF_DAY


def test_minutes_late_for_checkin():
    assert minutes_late_for_checkin(None) is None
    assert minutes_late_for_checkin(_at(10, 0)) == 0
    assert minutes_late_for_checkin(_at(10, 30)) == 30
    assert minutes_late_for_checkin(_at(11, 15)) == 75


def test_late_by_is_measured_from_eleven():
    assert late_by_minutes_for_checkin(None) is None
    assert late_by_minutes_for_checkin(_at(10, 0)) is None
    assert late_by_minutes_for_checkin(_at(11, 0)) is None
    assert late_by_minutes_for_checkin(_at(11, 15)) == 15
    assert late_by_minutes_for_checkin(_at(12, 0)) == 60


def test_full_day_requires_at_least_five_hours():
    assert _worked_full_day(5 * 60) is True
    assert _worked_full_day(5 * 60 - 1) is False
    assert _worked_full_day(4 * 60) is False


def test_late_stays_late_when_hours_made_up_after_five():
    # 11:01+ with 5+ hours → LATE; under 5 hours → HALF_DAY
    assert status_after_checkout(AttendanceStatus.LATE, 7 * 60) == AttendanceStatus.LATE
    assert status_after_checkout(AttendanceStatus.LATE, 5 * 60) == AttendanceStatus.LATE
    assert status_after_checkout(AttendanceStatus.LATE, 4 * 60) == AttendanceStatus.HALF_DAY


def test_present_under_five_hours_becomes_half_day():
    assert status_after_checkout(AttendanceStatus.PRESENT, 5 * 60) == AttendanceStatus.PRESENT
    assert status_after_checkout(AttendanceStatus.PRESENT, 4 * 60) == AttendanceStatus.HALF_DAY


def test_after_1pm_checkin_becomes_late_when_five_plus_hours():
    # Check-in after 1 PM is HALF_DAY until checkout; 5h 43m → LATE not HALF_DAY
    assert status_after_checkout(AttendanceStatus.HALF_DAY, 5 * 60 + 43) == AttendanceStatus.LATE
    assert status_after_checkout(AttendanceStatus.HALF_DAY, 5 * 60) == AttendanceStatus.LATE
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
    assert derive_attendance_status(_at(11, 15), None, None) == AttendanceStatus.LATE
    assert derive_attendance_status(_at(14, 4), None, None) == AttendanceStatus.HALF_DAY
    assert derive_attendance_status(_at(10, 0), _at(12, 0), 120) == AttendanceStatus.HALF_DAY
    assert derive_attendance_status(_at(11, 15), _at(18, 15), 7 * 60) == AttendanceStatus.LATE
    # 14:04–19:47 = 5h 43m → LATE (not HALF_DAY) once checked out
    assert derive_attendance_status(_at(14, 4), _at(19, 47), 5 * 60 + 43) == AttendanceStatus.LATE
    assert derive_attendance_status(None, None, None) == AttendanceStatus.ABSENT
    assert (
        derive_attendance_status(None, None, None, preserve_leave=True) == AttendanceStatus.LEAVE
    )


def test_recompute_derived_fields_updates_stale_late_status():
    row = Attendance(
        check_in_time=_at(10, 45),
        check_out_time=None,
        total_minutes=None,
        status=AttendanceStatus.LATE,
    )
    recompute_attendance_derived_fields(row)
    assert row.status == AttendanceStatus.PRESENT


def test_recompute_total_from_updated_times():
    row = Attendance(
        check_in_time=_at(10, 0),
        check_out_time=_at(10, 9),
        total_minutes=9,
    )
    row.check_out_time = _at(17, 0)
    _recompute_total_minutes(row)
    assert row.total_minutes == 7 * 60
    assert skipped_minutes_for_shift(row.total_minutes) is None


def test_working_days_are_monday_to_friday():
    # 2026-10-19 is a Monday
    assert is_working_day(date(2026, 10, 19)) is True
    assert is_working_day(date(2026, 10, 23)) is True  # Friday
    assert is_working_day(date(2026, 10, 24)) is False  # Saturday
    assert is_working_day(date(2026, 10, 25)) is False  # Sunday


def test_absence_eligible_date_waits_until_shift_end():
    monday_morning = datetime(2026, 10, 19, 11, 0, tzinfo=BUSINESS_TZ)
    assert latest_absence_eligible_date(monday_morning) == date(2026, 10, 16)  # prior Friday

    monday_evening = datetime(2026, 10, 19, 17, 0, tzinfo=BUSINESS_TZ)
    assert latest_absence_eligible_date(monday_evening) == date(2026, 10, 19)

    saturday = datetime(2026, 10, 24, 12, 0, tzinfo=BUSINESS_TZ)
    assert latest_absence_eligible_date(saturday) == date(2026, 10, 23)  # Friday
