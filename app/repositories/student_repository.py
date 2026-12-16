from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.student_profile import StudentProfile, StudentStatus
from app.models.user import User
from app.repositories.base import BaseRepository


class StudentRepository(BaseRepository[StudentProfile]):
    """Repository for StudentProfile queries with joined User data."""

    def __init__(self, db: Session) -> None:
        super().__init__(StudentProfile, db)

    def get_by_id_with_user(self, profile_id: int) -> StudentProfile | None:
        stmt = (
            select(StudentProfile)
            .options(joinedload(StudentProfile.user))
            .where(StudentProfile.id == profile_id)
        )
        return self.db.scalar(stmt)

    def get_by_user_id(self, user_id: int) -> StudentProfile | None:
        stmt = select(StudentProfile).where(StudentProfile.user_id == user_id)
        return self.db.scalar(stmt)

    def list_with_user(
        self,
        *,
        status_filter: StudentStatus | None = None,
        search: str | None = None,
    ) -> list[StudentProfile]:
        stmt = (
            select(StudentProfile)
            .join(StudentProfile.user)
            .options(joinedload(StudentProfile.user))
            .order_by(StudentProfile.id.desc())
        )
        if status_filter is not None:
            stmt = stmt.where(StudentProfile.status == status_filter)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    User.email.ilike(term),
                    StudentProfile.city.ilike(term),
                    StudentProfile.target_level.ilike(term),
                )
            )
        return list(self.db.scalars(stmt).all())
