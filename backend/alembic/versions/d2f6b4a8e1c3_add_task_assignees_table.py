"""add task_assignees table (multiple employees per task)

Revision ID: d2f6b4a8e1c3
Revises: c5e8a1f3d9b7
Create Date: 2026-10-09 00:00:00.000000

"""
import uuid
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'd2f6b4a8e1c3'
down_revision: Union[str, None] = 'c5e8a1f3d9b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'task_assignees',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('task_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('employee_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id']),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('task_id', 'employee_id', name='uq_task_assignee'),
    )

    # Backfill: every task that already has a single assigned_to becomes that
    # employee's row in the new many-to-many table, so nobody loses access to
    # tasks they were already assigned to.
    conn = op.get_bind()
    tasks_table = sa.table(
        'tasks',
        sa.column('id', postgresql.UUID(as_uuid=True)),
        sa.column('assigned_to', postgresql.UUID(as_uuid=True)),
    )
    task_assignees_table = sa.table(
        'task_assignees',
        sa.column('id', postgresql.UUID(as_uuid=True)),
        sa.column('created_at', sa.DateTime(timezone=True)),
        sa.column('updated_at', sa.DateTime(timezone=True)),
        sa.column('task_id', postgresql.UUID(as_uuid=True)),
        sa.column('employee_id', postgresql.UUID(as_uuid=True)),
    )

    existing = conn.execute(
        sa.select(tasks_table.c.id, tasks_table.c.assigned_to).where(tasks_table.c.assigned_to.isnot(None))
    ).fetchall()

    if existing:
        now = datetime.now(timezone.utc)
        op.bulk_insert(
            task_assignees_table,
            [
                {
                    "id": uuid.uuid4(),
                    "created_at": now,
                    "updated_at": now,
                    "task_id": row.id,
                    "employee_id": row.assigned_to,
                }
                for row in existing
            ],
        )


def downgrade() -> None:
    op.drop_table('task_assignees')
