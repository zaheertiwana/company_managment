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


async def _task_stats(db: AsyncSession, milestone_ids: list[uuid.UUID]) -> dict[uuid.UUID, tuple[int, int]]:
    """milestone_id -> (total, completed) over its non-deleted tasks."""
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

    stats: dict[uuid.UUID, tuple[int, int]] = {}
    for milestone_id, by_status in by_milestone.items():
        total = sum(by_status.values())
        completed = by_status.get(TaskStatus.COMPLETED, 0)
        stats[milestone_id] = (total, completed)
    return stats


def _progress_for_status(milestone_status: MilestoneStatus) -> int:
    if milestone_status == MilestoneStatus.COMPLETED:
        return 100
    if milestone_status == MilestoneStatus.NOT_STARTED:
        return 0
    return 50


def _status_for_progress(progress_percentage: int) -> MilestoneStatus:
    if progress_percentage >= 100:
        return MilestoneStatus.COMPLETED
    if progress_percentage <= 0:
        return MilestoneStatus.NOT_STARTED
    return MilestoneStatus.IN_PROGRESS


def _apply_task_counts(milestone: Milestone, stats: dict[uuid.UUID, tuple[int, int]]) -> Milestone:
    total, completed = stats.get(milestone.id, (0, 0))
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
    return [_apply_task_counts(m, stats) for m in milestones]


async def get_milestone(db: AsyncSession, milestone_id: uuid.UUID) -> Milestone | None:
    result = await db.execute(
        select(Milestone).where(Milestone.id == milestone_id, Milestone.deleted_at.is_(None))
    )
    milestone = result.scalar_one_or_none()
    if milestone is None:
        return None
    stats = await _task_stats(db, [milestone.id])
    return _apply_task_counts(milestone, stats)


async def project_progress_percentage(db: AsyncSession, project_id: uuid.UUID) -> int:
    """Average of milestone progress percentages (0 when the project has none)."""
    result = await db.execute(
        select(func.avg(Milestone.progress_percentage)).where(
            Milestone.project_id == project_id, Milestone.deleted_at.is_(None)
        )
    )
    avg = result.scalar_one_or_none()
    if avg is None:
        return 0
    return int(round(float(avg)))


async def progress_for_projects(
    db: AsyncSession, project_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    if not project_ids:
        return {}
    result = await db.execute(
        select(Milestone.project_id, func.avg(Milestone.progress_percentage))
        .where(Milestone.project_id.in_(project_ids), Milestone.deleted_at.is_(None))
        .group_by(Milestone.project_id)
    )
    return {project_id: int(round(float(avg))) for project_id, avg in result.all()}


async def create_milestone(db: AsyncSession, current_user: CurrentUser, payload: MilestoneCreate) -> Milestone:
    sequence = payload.sequence
    if sequence is None:
        result = await db.execute(
            select(func.max(Milestone.sequence)).where(
                Milestone.project_id == payload.project_id, Milestone.deleted_at.is_(None)
            )
        )
        sequence = (result.scalar_one_or_none() or 0) + 1

    status_value = payload.status
    progress = payload.progress_percentage
    if status_value == MilestoneStatus.COMPLETED:
        progress = 100
    elif status_value == MilestoneStatus.NOT_STARTED:
        progress = 0
    elif progress in (0, 100):
        progress = 50

    milestone = Milestone(
        project_id=payload.project_id,
        title=payload.title,
        description=payload.description,
        sequence=sequence,
        due_date=payload.due_date,
        status=status_value,
        progress_percentage=progress,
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
    return _apply_task_counts(milestone, {})


async def update_milestone(
    db: AsyncSession, current_user: CurrentUser, milestone: Milestone, payload: MilestoneUpdate
) -> Milestone:
    changes = payload.model_dump(exclude_unset=True)

    if "status" in changes and "progress_percentage" not in changes:
        changes["progress_percentage"] = _progress_for_status(changes["status"])
    elif "progress_percentage" in changes and "status" not in changes:
        changes["status"] = _status_for_progress(changes["progress_percentage"])
    elif "status" in changes and "progress_percentage" in changes:
        # Both provided — keep them, but clamp progress to match COMPLETED/NOT_STARTED extremes.
        if changes["status"] == MilestoneStatus.COMPLETED:
            changes["progress_percentage"] = 100
        elif changes["status"] == MilestoneStatus.NOT_STARTED:
            changes["progress_percentage"] = 0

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
    return _apply_task_counts(milestone, stats)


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

    for m in sorted(earlier_milestones, key=lambda x: x.sequence):
        if m.status != MilestoneStatus.COMPLETED:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f'Complete milestone "{m.title}" (step {m.sequence}) before working on this one.',
            )
