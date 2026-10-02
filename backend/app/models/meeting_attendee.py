import uuid

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPKMixin


class MeetingAttendee(UUIDPKMixin, TimestampMixin, Base):
    """An employee invited to a meeting — notified when added so they know to attend."""

    __tablename__ = "meeting_attendees"
    __table_args__ = (UniqueConstraint("meeting_note_id", "employee_id", name="uq_meeting_attendee"),)

    meeting_note_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meeting_notes.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False
    )
