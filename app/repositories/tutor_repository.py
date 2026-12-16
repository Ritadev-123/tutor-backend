from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.tutor_profile import TutorProfile, VerificationStatus
from app.models.user import User
from app.repositories.base import BaseRepository


class TutorRepository(BaseRepository[TutorProfile]):
    """Repository for TutorProfile queries with joined User data."""

    def __init__(self, db: Session) -> None:
        super().__init__(TutorProfile, db)

    def get_by_id_with_user(self, profile_id: int) -> TutorProfile | None:
        stmt = (
            select(TutorProfile)
            .options(joinedload(TutorProfile.user))
            .where(TutorProfile.id == profile_id)
        )
        return self.db.scalar(stmt)

    def get_by_user_id(self, user_id: int) -> TutorProfile | None:
        stmt = select(TutorProfile).where(TutorProfile.user_id == user_id)
        return self.db.scalar(stmt)

    def list_with_user(
        self,
        *,
        status_filter: VerificationStatus | None = None,
        search: str | None = None,
    ) -> list[TutorProfile]:
        stmt = (
            select(TutorProfile)
            .join(TutorProfile.user)
            .options(joinedload(TutorProfile.user))
            .order_by(TutorProfile.id.desc())
        )
        if status_filter is not None:
            stmt = stmt.where(TutorProfile.verification_status == status_filter)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    User.email.ilike(term),
                    TutorProfile.city.ilike(term),
                    TutorProfile.qualification.ilike(term),
                )
            )
        return list(self.db.scalars(stmt).all())
