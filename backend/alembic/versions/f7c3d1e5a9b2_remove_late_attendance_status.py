"""remove late attendance status from stored rows

Revision ID: f7c3d1e5a9b2
Revises: e6b2c9d4f8a1
Create Date: 2026-11-26 00:00:00.000000

LATE is no longer used. Recompute from check-in/out:
- no checkout: HALF_DAY if check-in at/after 13:00, else PRESENT
- with checkout: HALF_DAY if under 5h, else PRESENT
- no check-in (not LEAVE): ABSENT

The LATE enum value remains in Postgres for compatibility but is unused.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "f7c3d1e5a9b2"
down_revision: Union[str, None] = "e6b2c9d4f8a1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BUSINESS_TZ = "Asia/Karachi"
HALF_DAY_AFTER = 180  # minutes after 10:00 → 13:00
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
                    ELSE 'PRESENT'::attendance_status
                END
            WHEN total_minutes < {MIN_FULL_DAY}
                THEN 'HALF_DAY'::attendance_status
            ELSE 'PRESENT'::attendance_status
        END
        WHERE check_in_time IS NOT NULL
        """
    )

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
