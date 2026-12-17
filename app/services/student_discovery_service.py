import math

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.student_profile import StudentProfile
from app.models.user import User, UserRole
from app.repositories.student_repository import StudentRepository
from app.repositories.tutor_repository import TutorRepository
from app.schemas.student_discovery import (
    PaginatedStudentsResponse,
    PublicStudentItem,
    StudentFilterOptionsResponse,
)
from app.services.base import BaseService


class StudentDiscoveryService(BaseService[StudentProfile, StudentRepository]):
    """OOP service for tutor-facing student discovery, filtering, and pagination."""

    def __init__(self, db: Session) -> None:
        super().__init__(StudentRepository(db))

    @staticmethod
    def _to_public_item(profile: StudentProfile) -> PublicStudentItem:
        user = profile.user
        return PublicStudentItem(
            id=profile.id,
            user_id=profile.user_id,
            full_name=user.full_name,
            avatar_url=user.avatar_url,
            target_level=profile.target_level,
            school_or_college=profile.school_or_college,
            subjects_needed=profile.subjects_needed or [],
            learning_mode=profile.learning_mode,
            city=profile.city,
            monthly_budget=profile.monthly_budget,
            preferred_timing=profile.preferred_timing,
            bio=profile.bio,
            plan_name=profile.plan_name,
            status=profile.status,
        )

    def list_students(
        self,
        *,
        search: str | None = None,
        subjects: list[str] | None = None,
        level: str | None = None,
        learning_mode: str | None = None,
        min_budget: int | None = None,
        sort_by: str = "best_match",
        page: int = 1,
        per_page: int = 10,
        current_user: User | None = None,
    ) -> PaginatedStudentsResponse:
        tutor_subjects: list[str] | None = None
        tutor_city: str | None = None
        tutor_mode: str | None = None

        if (
            sort_by == "best_match"
            and current_user is not None
            and current_user.role == UserRole.TEACHER
        ):
            tutor_profile = TutorRepository(self.repository.db).get_by_user_id(
                current_user.id
            )
            if tutor_profile:
                tutor_subjects = tutor_profile.subjects or []
                tutor_city = tutor_profile.city
                tutor_mode = tutor_profile.teaching_mode

        rows, total = self.repository.list_active_students(
            search=search,
            subjects=subjects,
            level=level,
            learning_mode=learning_mode,
            min_budget=min_budget,
            sort_by=sort_by,
            page=page,
            per_page=per_page,
            tutor_subjects=tutor_subjects,
            tutor_city=tutor_city,
            tutor_mode=tutor_mode,
        )
        total_pages = max(1, math.ceil(total / per_page)) if total > 0 else 1
        return PaginatedStudentsResponse(
            items=[self._to_public_item(row) for row in rows],
            total=total,
            page=page,
            per_page=per_page,
            total_pages=total_pages,
        )

    def get_filter_options(self) -> StudentFilterOptionsResponse:
        data = self.repository.get_active_filter_options()
        return StudentFilterOptionsResponse(**data)

    def get_student(self, student_id: int) -> PublicStudentItem:
        profile = self.repository.get_active_by_id(student_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active student not found.",
            )
        return self._to_public_item(profile)
