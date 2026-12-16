import enum

from sqlalchemy import Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class StudentStatus(str, enum.Enum):
    """Student account status."""

    ACTIVE = "active"
    SUSPENDED = "suspended"


class StudentProfile(BaseModel):
    """1-to-1 profile for users with role='student'."""

    __tablename__ = "student_profiles"

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    target_level: Mapped[str] = mapped_column(
        String(120), default="Class 12", nullable=False
    )
    school_or_college: Mapped[str | None] = mapped_column(String(200), nullable=True)
    subjects_needed: Mapped[list[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    learning_mode: Mapped[str] = mapped_column(
        String(40), default="Online", nullable=False
    )
    city: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    monthly_budget: Mapped[str | None] = mapped_column(String(80), nullable=True)
    preferred_timing: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[StudentStatus] = mapped_column(
        Enum(
            StudentStatus,
            name="student_status",
            values_callable=lambda x: [e.value for e in x],
        ),
        default=StudentStatus.ACTIVE,
        nullable=False,
    )
    plan_name: Mapped[str] = mapped_column(String(50), default="Free", nullable=False)

    user = relationship("User", back_populates="student_profile")
