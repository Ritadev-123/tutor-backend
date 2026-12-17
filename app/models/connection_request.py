import enum

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class ConnectionStatus(str, enum.Enum):
    """Lifecycle status of a student-tutor connection request."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ConnectionRequest(BaseModel):
    """Represents a connection / trial request between a Student and a Tutor."""

    __tablename__ = "connection_requests"

    student_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tutor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("tutor_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    initiated_by: Mapped[str] = mapped_column(String(20), nullable=False)
    billing_mode: Mapped[str] = mapped_column(String(20), default="hourly", nullable=False)
    preferred_slot: Mapped[str | None] = mapped_column(String(120), nullable=True)
    goal_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ConnectionStatus] = mapped_column(
        Enum(
            ConnectionStatus,
            name="connection_status",
            values_callable=lambda x: [e.value for e in x],
        ),
        default=ConnectionStatus.PENDING,
        nullable=False,
    )

    student = relationship("StudentProfile")
    tutor = relationship("TutorProfile")
