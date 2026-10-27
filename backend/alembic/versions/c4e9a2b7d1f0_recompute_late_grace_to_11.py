"""recompute late status for 11:00 grace deadline

Revision ID: c4e9a2b7d1f0
Revises: a1b2c3d4e5f6
Create Date: 2026-10-27 00:00:00.000000

Check-in at or before 11:00 Asia/Karachi is no longer LATE.
Late-by display is computed in app code from 11:00; this migration only
fixes stored status on older rows.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "c4e9a2b7d1f0"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Same rules as attendance_service: grace through 11:00; full day ≥ 5 hours.
BUSINESS_TZ = "Asia/Karachi"
MIN_FULL_DAY_MINUTES = 5 * 60


def upgrade() -> None:
    # LATE + check-in ≤ 11:00 → PRESENT, unless worked under 5h → HALF_DAY.
    op.execute(
        f"""
        UPDATE attendance
        SET status = CASE
            WHEN total_minutes IS NOT NULL AND total_minutes < {MIN_FULL_DAY_MINUTES}
                THEN 'HALF_DAY'::attendance_status
            ELSE 'PRESENT'::attendance_status
        END
        WHERE status = 'LATE'
          AND check_in_time IS NOT NULL
          AND (check_in_time AT TIME ZONE '{BUSINESS_TZ}')::time <= TIME '11:00:00'
        """
    )


def downgrade() -> None:
    # Cannot reliably restore previous LATE markings after the rule change.
    pass
