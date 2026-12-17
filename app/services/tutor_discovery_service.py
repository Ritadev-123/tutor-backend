import math

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.tutor_profile import TutorProfile
from app.models.user import User, UserRole
from app.repositories.student_repository import StudentRepository
from app.repositories.tutor_repository import TutorRepository
from app.schemas.tutor import (
    PaginatedTutorsResponse,
    PublicTutorItem,
    TutorFilterOptionsResponse,
)
from app.services.base import BaseService


class TutorDiscoveryService(BaseService[TutorProfile, TutorRepository]):
    """OOP service for student-facing tutor discovery, filtering, and pagination."""

    def __init__(self, db: Session) -> None:
        super().__init__(TutorRepository(db))

    @staticmethod
    def _to_public_item(profile: TutorProfile) -> PublicTutorItem:
        user = profile.user
        return PublicTutorItem(
            id=profile.id,
            user_id=profile.user_id,
            full_name=user.full_name,
            avatar_url=user.avatar_url,
            headline=profile.headline,
            qualification=profile.qualification,
            target_level=profile.target_level,
            experience_years=profile.experience_years,
            subjects=profile.subjects or [],
            teaching_mode=profile.teaching_mode,
            city=profile.city,
            hourly_fee=profile.hourly_fee,
            monthly_fee=profile.monthly_fee,
            preferred_timing=profile.preferred_timing,
            bio=profile.bio,
            verification_status=profile.verification_status,
        )

    def list_tutors(
        self,
        *,
        search: str | None = None,
        subjects: list[str] | None = None,
        min_experience: int | None = None,
        teaching_mode: str | None = None,
        level: str | None = None,
        billing_mode: str = "hourly",
        max_budget: int | None = None,
        sort_by: str = "best_match",
        page: int = 1,
        per_page: int = 10,
        current_user: User | None = None,
    ) -> PaginatedTutorsResponse:
        student_subjects: list[str] | None = None
        student_city: str | None = None
        student_mode: str | None = None

        if (
            sort_by == "best_match"
            and current_user is not None
            and current_user.role == UserRole.STUDENT
        ):
            student_profile = StudentRepository(self.repository.db).get_by_user_id(
                current_user.id
            )
            if student_profile:
                student_subjects = student_profile.subjects_needed or []
                student_city = student_profile.city
                student_mode = student_profile.learning_mode

        rows, total = self.repository.list_verified_tutors(
            search=search,
            subjects=subjects,
            min_experience=min_experience,
            teaching_mode=teaching_mode,
            level=level,
            billing_mode=billing_mode,
            max_budget=max_budget,
            sort_by=sort_by,
            page=page,
            per_page=per_page,
            student_subjects=student_subjects,
            student_city=student_city,
            student_mode=student_mode,
        )
        total_pages = max(1, math.ceil(total / per_page)) if total > 0 else 1
        return PaginatedTutorsResponse(
            items=[self._to_public_item(row) for row in rows],
            total=total,
            page=page,
            per_page=per_page,
            total_pages=total_pages,
        )

    def get_filter_options(self) -> TutorFilterOptionsResponse:
        data = self.repository.get_verified_filter_options()
        return TutorFilterOptionsResponse(**data)

    def get_tutor(self, tutor_id: int) -> PublicTutorItem:
        profile = self.repository.get_verified_by_id(tutor_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Verified tutor not found.",
            )
        return self._to_public_item(profile)
