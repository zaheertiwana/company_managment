"""add milestones table and tasks.milestone_id

Revision ID: b1d4f7a9c2e6
Revises: a8c3e5f7b9d2
Create Date: 2026-10-02 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'b1d4f7a9c2e6'
down_revision: Union[str, None] = 'a8c3e5f7b9d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'milestones',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('projects.id'), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('sequence', sa.Integer(), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('employees.id'), nullable=False),
    )
    op.create_index('ix_milestones_project_id', 'milestones', ['project_id'])
    op.add_column(
        'tasks',
        sa.Column('milestone_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('milestones.id'), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('tasks', 'milestone_id')
    op.drop_index('ix_milestones_project_id', table_name='milestones')
    op.drop_table('milestones')
