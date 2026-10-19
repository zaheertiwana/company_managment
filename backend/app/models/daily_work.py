import uuid
from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, Numeric, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin, UUIDPKMixin
from app.models.enums import DailyWorkStatus


class DailyWorkUpdate(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "daily_work_updates"

    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=True
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    hours_worked: Mapped[float] = mapped_column(Numeric(4, 2), default=0, nullable=False)
    status: Mapped[DailyWorkStatus] = mapped_column(
        Enum(DailyWorkStatus, name="daily_work_status"),
        default=DailyWorkStatus.IN_PROGRESS,
        nullable=False,
    )
    progress_percentage: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    blockers: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    employee = relationship("Employee", back_populates="daily_work_updates")
    project = relationship("Project", back_populates="daily_work_updates")
    task = relationship("Task", back_populates="daily_work_updates")
