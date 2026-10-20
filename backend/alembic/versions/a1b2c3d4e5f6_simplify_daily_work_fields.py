"""make daily work project_id optional and hours default 0

Revision ID: a1b2c3d4e5f6
Revises: f8a2c4e6b0d1
Create Date: 2026-10-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "f8a2c4e6b0d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "daily_work_updates",
        "project_id",
        existing_type=sa.UUID(),
        nullable=True,
    )
    op.alter_column(
        "daily_work_updates",
        "hours_worked",
        existing_type=sa.Numeric(4, 2),
        server_default="0",
        nullable=False,
    )


def downgrade() -> None:
    op.execute(
        "UPDATE daily_work_updates SET project_id = "
        "(SELECT id FROM projects WHERE deleted_at IS NULL LIMIT 1) "
        "WHERE project_id IS NULL"
    )
    op.alter_column(
        "daily_work_updates",
        "project_id",
        existing_type=sa.UUID(),
        nullable=False,
    )
    op.alter_column(
        "daily_work_updates",
        "hours_worked",
        existing_type=sa.Numeric(4, 2),
        server_default=None,
        nullable=False,
    )
