import enum

from sqlalchemy import Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class VerificationStatus(str, enum.Enum):
    """Tutor verification & account status."""

    PENDING = "pending"
    VERIFIED = "verified"
    SUSPENDED = "suspended"


class TutorProfile(BaseModel):
    """1-to-1 profile for users with role='teacher'."""

    __tablename__ = "tutor_profiles"

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    headline: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_level: Mapped[str | None] = mapped_column(String(120), nullable=True)
    qualification: Mapped[str | None] = mapped_column(String(180), nullable=True)
    experience_years: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    subjects: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    teaching_mode: Mapped[str] = mapped_column(
        String(40), default="Online", nullable=False
    )
    city: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    hourly_fee: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    monthly_fee: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    preferred_timing: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(
            VerificationStatus,
            name="verification_status",
            values_callable=lambda x: [e.value for e in x],
        ),
        default=VerificationStatus.PENDING,
        nullable=False,
    )
    plan_name: Mapped[str] = mapped_column(String(50), default="None", nullable=False)

    user = relationship("User", back_populates="tutor_profile")
