import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.models.enums import MilestoneStatus, TaskStatus
from app.models.milestone import Milestone
from app.models.task import Task
from app.schemas.milestone import MilestoneCreate, MilestoneUpdate
from app.services.audit import record_audit_log
from app.utils.serialization import jsonable_dict


async def _task_stats(db: AsyncSession, milestone_ids: list[uuid.UUID]) -> dict[uuid.UUID, tuple[int, int, int]]:
    """milestone_id -> (total, completed, started) over its non-deleted tasks."""
    if not milestone_ids:
        return {}
    result = await db.execute(
        select(Task.milestone_id, Task.status, func.count(Task.id))
        .where(Task.milestone_id.in_(milestone_ids), Task.deleted_at.is_(None))
        .group_by(Task.milestone_id, Task.status)
    )
    by_milestone: dict[uuid.UUID, dict[TaskStatus, int]] = {}
    for milestone_id, task_status, count in result.all():
        by_milestone.setdefault(milestone_id, {})[task_status] = count

    stats: dict[uuid.UUID, tuple[int, int, int]] = {}
    for milestone_id, by_status in by_milestone.items():
        total = sum(by_status.values())
        completed = by_status.get(TaskStatus.COMPLETED, 0)
        todo = by_status.get(TaskStatus.TODO, 0)
        stats[milestone_id] = (total, completed, total - todo)
    return stats


def _derive_status(total: int, completed: int, started: int) -> MilestoneStatus:
    if total == 0:
        return MilestoneStatus.NOT_STARTED
    if completed == total:
        return MilestoneStatus.COMPLETED
    if started == 0:
        return MilestoneStatus.NOT_STARTED
    return MilestoneStatus.IN_PROGRESS


def _apply_stats(milestone: Milestone, stats: dict[uuid.UUID, tuple[int, int, int]]) -> Milestone:
    total, completed, started = stats.get(milestone.id, (0, 0, 0))
    milestone.status = _derive_status(total, completed, started)  # type: ignore[attr-defined]
    milestone.task_count = total  # type: ignore[attr-defined]
    milestone.completed_task_count = completed  # type: ignore[attr-defined]
    return milestone


async def list_milestones(db: AsyncSession, project_id: uuid.UUID) -> list[Milestone]:
    result = await db.execute(
        select(Milestone)
        .where(Milestone.project_id == project_id, Milestone.deleted_at.is_(None))
        .order_by(Milestone.sequence)
    )
    milestones = list(result.scalars().all())
    stats = await _task_stats(db, [m.id for m in milestones])
    return [_apply_stats(m, stats) for m in milestones]


async def get_milestone(db: AsyncSession, milestone_id: uuid.UUID) -> Milestone | None:
    result = await db.execute(
        select(Milestone).where(Milestone.id == milestone_id, Milestone.deleted_at.is_(None))
    )
    milestone = result.scalar_one_or_none()
    if milestone is None:
        return None
    stats = await _task_stats(db, [milestone.id])
    return _apply_stats(milestone, stats)


async def create_milestone(db: AsyncSession, current_user: CurrentUser, payload: MilestoneCreate) -> Milestone:
    sequence = payload.sequence
    if sequence is None:
        result = await db.execute(
            select(func.max(Milestone.sequence)).where(
                Milestone.project_id == payload.project_id, Milestone.deleted_at.is_(None)
            )
        )
        sequence = (result.scalar_one_or_none() or 0) + 1

    milestone = Milestone(
        project_id=payload.project_id,
        title=payload.title,
        description=payload.description,
        sequence=sequence,
        due_date=payload.due_date,
        created_by=current_user.employee_id,
    )
    db.add(milestone)
    await db.flush()
    await record_audit_log(
        db, user_id=current_user.id, action="create", entity_type="milestone",
        entity_id=milestone.id, new_value={"title": milestone.title, "sequence": sequence},
    )
    await db.commit()
    await db.refresh(milestone)
    return _apply_stats(milestone, {})


async def update_milestone(
    db: AsyncSession, current_user: CurrentUser, milestone: Milestone, payload: MilestoneUpdate
) -> Milestone:
    changes = payload.model_dump(exclude_unset=True)
    old_value = {field: getattr(milestone, field) for field in changes}
    for field, value in changes.items():
        setattr(milestone, field, value)

    await record_audit_log(
        db, user_id=current_user.id, action="update", entity_type="milestone",
        entity_id=milestone.id, old_value=jsonable_dict(old_value), new_value=jsonable_dict(changes),
    )
    await db.commit()
    await db.refresh(milestone)
    stats = await _task_stats(db, [milestone.id])
    return _apply_stats(milestone, stats)


async def delete_milestone(db: AsyncSession, current_user: CurrentUser, milestone: Milestone) -> None:
    # A milestone is just an organizational checkpoint — removing it un-links its
    # tasks rather than taking them down too.
    await db.execute(update(Task).where(Task.milestone_id == milestone.id).values(milestone_id=None))
    milestone.deleted_at = datetime.now(timezone.utc)
    await record_audit_log(
        db, user_id=current_user.id, action="delete", entity_type="milestone",
        entity_id=milestone.id, new_value={"deleted_at": milestone.deleted_at.isoformat()},
    )
    await db.commit()


async def check_sequential_gate(db: AsyncSession, project_id: uuid.UUID, milestone_id: uuid.UUID) -> None:
    """Raise 400 if an earlier-sequence milestone in the same project isn't complete
    yet — a task's status can't move off TODO until its own milestone is unblocked."""
    result = await db.execute(
        select(Milestone).where(
            Milestone.project_id == project_id,
            Milestone.sequence < select(Milestone.sequence).where(Milestone.id == milestone_id).scalar_subquery(),
            Milestone.deleted_at.is_(None),
        )
    )
    earlier_milestones = list(result.scalars().all())
    if not earlier_milestones:
        return

    stats = await _task_stats(db, [m.id for m in earlier_milestones])
    for m in sorted(earlier_milestones, key=lambda x: x.sequence):
        total, completed, started = stats.get(m.id, (0, 0, 0))
        if _derive_status(total, completed, started) != MilestoneStatus.COMPLETED:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f'Complete milestone "{m.title}" (step {m.sequence}) before working on this one.',
            )
