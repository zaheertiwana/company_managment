"""recompute attendance status from check-in/out times

Revision ID: d5a1b8c3e7f2
Revises: c4e9a2b7d1f0
Create Date: 2026-11-06 00:00:00.000000

Applies the same rules as attendance_service.derive_attendance_status:
- no check-in → ABSENT (LEAVE rows without check-in stay LEAVE)
- check-in only → PRESENT / LATE / HALF_DAY from arrival time (grace through 11:00)
- with check-out → also HALF_DAY when under 5 hours (unless already LATE/HALF_DAY from arrival)
"""
from typing import Sequence, Union

from alembic import op


revision: str = "d5a1b8c3e7f2"
down_revision: Union[str, None] = "c4e9a2b7d1f0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BUSINESS_TZ = "Asia/Karachi"
# Minutes after local 10:00.
LATE_AFTER = 60  # > 11:00
HALF_DAY_AFTER = 180  # >= 13:00
MIN_FULL_DAY = 5 * 60


def upgrade() -> None:
    # Refresh totals from stored times first (clears stale values after checkout edits).
    op.execute(
        """
        UPDATE attendance
        SET total_minutes = CASE
            WHEN check_in_time IS NOT NULL AND check_out_time IS NOT NULL
                THEN FLOOR(EXTRACT(EPOCH FROM (check_out_time - check_in_time)) / 60)::int
            ELSE NULL
        END
        """
    )

    # Local minutes past midnight for check-in.
    local_mins = (
        f"(EXTRACT(HOUR FROM (check_in_time AT TIME ZONE '{BUSINESS_TZ}')) * 60 "
        f"+ EXTRACT(MINUTE FROM (check_in_time AT TIME ZONE '{BUSINESS_TZ}')))"
    )
    start_mins = 10 * 60

    # Checked-in rows: status from arrival + worked minutes.
    op.execute(
        f"""
        UPDATE attendance
        SET status = CASE
            WHEN ({local_mins}) - {start_mins} >= {HALF_DAY_AFTER}
                THEN 'HALF_DAY'::attendance_status
            WHEN ({local_mins}) - {start_mins} > {LATE_AFTER}
                THEN 'LATE'::attendance_status
            WHEN check_out_time IS NOT NULL
                 AND total_minutes IS NOT NULL
                 AND total_minutes < {MIN_FULL_DAY}
                THEN 'HALF_DAY'::attendance_status
            ELSE 'PRESENT'::attendance_status
        END
        WHERE check_in_time IS NOT NULL
        """
    )

    # No check-in and not leave → ABSENT.
    op.execute(
        """
        UPDATE attendance
        SET status = 'ABSENT'::attendance_status
        WHERE check_in_time IS NULL
          AND status <> 'LEAVE'
        """
    )


def downgrade() -> None:
    pass
