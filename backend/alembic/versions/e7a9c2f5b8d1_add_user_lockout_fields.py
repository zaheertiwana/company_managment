"""add failed_login_attempts and locked_at to users

Revision ID: e7a9c2f5b8d1
Revises: d2f6b4a8e1c3
Create Date: 2026-10-14 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e7a9c2f5b8d1'
down_revision: Union[str, None] = 'd2f6b4a8e1c3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column('failed_login_attempts', sa.Integer(), nullable=False, server_default='0'),
    )
    op.add_column('users', sa.Column('locked_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'locked_at')
    op.drop_column('users', 'failed_login_attempts')
