"""half day after checkout only when under 5 hours

Revision ID: e6b2c9d4f8a1
Revises: d5a1b8c3e7f2
Create Date: 2026-11-06 00:00:00.000000

Check-in after 1 PM stays HALF_DAY until checkout. After checkout:
HALF_DAY only if total < 5h; otherwise LATE if after 11:00, else PRESENT.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "e6b2c9d4f8a1"
down_revision: Union[str, None] = "d5a1b8c3e7f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BUSINESS_TZ = "Asia/Karachi"
LATE_AFTER = 60
HALF_DAY_AFTER = 180
MIN_FULL_DAY = 5 * 60


def upgrade() -> None:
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

    local_mins = (
        f"(EXTRACT(HOUR FROM (check_in_time AT TIME ZONE '{BUSINESS_TZ}')) * 60 "
        f"+ EXTRACT(MINUTE FROM (check_in_time AT TIME ZONE '{BUSINESS_TZ}')))"
    )
    start_mins = 10 * 60

    op.execute(
        f"""
        UPDATE attendance
        SET status = CASE
            WHEN check_out_time IS NULL OR total_minutes IS NULL THEN
                CASE
                    WHEN ({local_mins}) - {start_mins} >= {HALF_DAY_AFTER}
                        THEN 'HALF_DAY'::attendance_status
                    WHEN ({local_mins}) - {start_mins} > {LATE_AFTER}
                        THEN 'LATE'::attendance_status
                    ELSE 'PRESENT'::attendance_status
                END
            WHEN total_minutes < {MIN_FULL_DAY}
                THEN 'HALF_DAY'::attendance_status
            WHEN ({local_mins}) - {start_mins} > {LATE_AFTER}
                THEN 'LATE'::attendance_status
            ELSE 'PRESENT'::attendance_status
        END
        WHERE check_in_time IS NOT NULL
        """
    )


def downgrade() -> None:
    pass
