"""add deleted_at to users (so a deleted user actually disappears from listings,
distinct from the reversible is_active toggle)

Revision ID: a8c3e5f7b9d2
Revises: f3b6d8a1c4e7
Create Date: 2026-10-20 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a8c3e5f7b9d2'
down_revision: Union[str, None] = 'f3b6d8a1c4e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'deleted_at')
