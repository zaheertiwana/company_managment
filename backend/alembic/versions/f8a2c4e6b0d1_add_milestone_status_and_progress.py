"""add milestone status and progress_percentage

Revision ID: f8a2c4e6b0d1
Revises: d2f6b4a8e1c3
Create Date: 2026-10-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f8a2c4e6b0d1"
down_revision: Union[str, None] = "c7e2a4f8b1d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

milestone_status = sa.Enum(
    "NOT_STARTED",
    "IN_PROGRESS",
    "COMPLETED",
    name="milestone_status",
)


def upgrade() -> None:
    milestone_status.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "milestones",
        sa.Column(
            "status",
            milestone_status,
            nullable=False,
            server_default="NOT_STARTED",
        ),
    )
    op.add_column(
        "milestones",
        sa.Column(
            "progress_percentage",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    op.drop_column("milestones", "progress_percentage")
    op.drop_column("milestones", "status")
    milestone_status.drop(op.get_bind(), checkfirst=True)
