from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import PasswordManager
from app.models.student_profile import StudentProfile, StudentStatus
from app.models.tutor_profile import TutorProfile, VerificationStatus
from app.models.user import User, UserRole
from app.repositories.student_repository import StudentRepository
from app.repositories.tutor_repository import TutorRepository
from app.repositories.user_repository import UserRepository
from app.schemas.admin_management import (
    AdminStudentCreate,
    AdminStudentResponse,
    AdminStudentUpdate,
    AdminTutorCreate,
    AdminTutorResponse,
    AdminTutorUpdate,
)


class AdminManagementService:
    """OOP + DRY CRUD service for Admin Manage Tutors & Manage Students."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.tutor_repo = TutorRepository(db)
        self.student_repo = StudentRepository(db)

    def _create_user_account(
        self,
        *,
        full_name: str,
        email: str,
        mobile: str | None,
        password: str,
        role: UserRole,
        is_verified: bool,
        is_active: bool,
    ) -> User:
        normalized_email = email.strip().lower()
        if self.user_repo.get_by_email(normalized_email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        clean_mobile = mobile.strip() if mobile else None
        if clean_mobile and self.user_repo.get_by_mobile(clean_mobile):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this mobile number already exists.",
            )

        try:
            PasswordManager.validate_strength(password)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        return self.user_repo.create(
            {
                "full_name": full_name.strip(),
                "email": normalized_email,
                "mobile": clean_mobile,
                "password_hash": PasswordManager.hash_password(password),
                "role": role,
                "is_verified": is_verified,
                "is_active": is_active,
            }
        )

    @staticmethod
    def _to_tutor_response(profile: TutorProfile) -> AdminTutorResponse:
        return AdminTutorResponse(
            id=profile.id,
            user_id=profile.user_id,
            name=profile.user.full_name,
            email=profile.user.email,
            mobile=profile.user.mobile,
            avatar_url=profile.user.avatar_url,
            headline=profile.headline,
            qualification=profile.qualification,
            experience_years=profile.experience_years,
            subjects=profile.subjects or [],
            mode=profile.teaching_mode,
            city=profile.city,
            hourly_fee=profile.hourly_fee,
            monthly_fee=profile.monthly_fee,
            plan=profile.plan_name,
            status=profile.verification_status,
            joined_at=profile.created_at,
        )

    @staticmethod
    def _to_student_response(profile: StudentProfile) -> AdminStudentResponse:
        return AdminStudentResponse(
            id=profile.id,
            user_id=profile.user_id,
            name=profile.user.full_name,
            email=profile.user.email,
            mobile=profile.user.mobile,
            avatar_url=profile.user.avatar_url,
            target_level=profile.target_level,
            school_or_college=profile.school_or_college,
            subjects_needed=profile.subjects_needed or [],
            mode=profile.learning_mode,
            city=profile.city,
            monthly_budget=profile.monthly_budget,
            plan=profile.plan_name,
            status=profile.status,
            joined_at=profile.created_at,
        )

    # ---- Tutor CRUD ----

    def list_tutors(
        self,
        *,
        status_filter: VerificationStatus | None = None,
        search: str | None = None,
    ) -> list[AdminTutorResponse]:
        profiles = self.tutor_repo.list_with_user(
            status_filter=status_filter,
            search=search,
        )
        return [self._to_tutor_response(p) for p in profiles]

    def create_tutor(self, payload: AdminTutorCreate) -> AdminTutorResponse:
        user = self._create_user_account(
            full_name=payload.name,
            email=payload.email,
            mobile=payload.mobile,
            password=payload.password,
            role=UserRole.TEACHER,
            is_verified=payload.status == VerificationStatus.VERIFIED,
            is_active=payload.status != VerificationStatus.SUSPENDED,
        )
        profile = self.tutor_repo.create(
            {
                "user_id": user.id,
                "headline": payload.headline,
                "qualification": payload.qualification,
                "experience_years": payload.experience_years,
                "subjects": payload.subjects,
                "teaching_mode": payload.mode,
                "city": payload.city.strip(),
                "hourly_fee": payload.hourly_fee,
                "monthly_fee": payload.monthly_fee,
                "plan_name": payload.plan,
                "verification_status": payload.status,
            }
        )
        loaded = self.tutor_repo.get_by_id_with_user(profile.id)
        return self._to_tutor_response(loaded or profile)

    def update_tutor(
        self,
        profile_id: int,
        payload: AdminTutorUpdate,
    ) -> AdminTutorResponse:
        profile = self.tutor_repo.get_by_id_with_user(profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tutor not found.",
            )

        user_updates: dict = {}
        if payload.name is not None:
            user_updates["full_name"] = payload.name.strip()
        if payload.mobile is not None:
            user_updates["mobile"] = payload.mobile.strip() or None
        if payload.status is not None:
            user_updates["is_verified"] = payload.status == VerificationStatus.VERIFIED
            user_updates["is_active"] = payload.status != VerificationStatus.SUSPENDED
        if user_updates:
            self.user_repo.update(profile.user, user_updates)

        profile_updates: dict = {}
        field_map = {
            "headline": payload.headline,
            "qualification": payload.qualification,
            "experience_years": payload.experience_years,
            "subjects": payload.subjects,
            "teaching_mode": payload.mode,
            "city": payload.city.strip() if payload.city is not None else None,
            "hourly_fee": payload.hourly_fee,
            "monthly_fee": payload.monthly_fee,
            "plan_name": payload.plan,
            "verification_status": payload.status,
        }
        for key, val in field_map.items():
            if val is not None:
                profile_updates[key] = val

        if profile_updates:
            self.tutor_repo.update(profile, profile_updates)

        refreshed = self.tutor_repo.get_by_id_with_user(profile_id)
        return self._to_tutor_response(refreshed or profile)

    def delete_tutor(self, profile_id: int) -> None:
        profile = self.tutor_repo.get_by_id_with_user(profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tutor not found.",
            )
        self.user_repo.delete(profile.user)

    # ---- Student CRUD ----

    def list_students(
        self,
        *,
        status_filter: StudentStatus | None = None,
        search: str | None = None,
    ) -> list[AdminStudentResponse]:
        profiles = self.student_repo.list_with_user(
            status_filter=status_filter,
            search=search,
        )
        return [self._to_student_response(p) for p in profiles]

    def create_student(self, payload: AdminStudentCreate) -> AdminStudentResponse:
        user = self._create_user_account(
            full_name=payload.name,
            email=payload.email,
            mobile=payload.mobile,
            password=payload.password,
            role=UserRole.STUDENT,
            is_verified=True,
            is_active=payload.status != StudentStatus.SUSPENDED,
        )
        profile = self.student_repo.create(
            {
                "user_id": user.id,
                "target_level": payload.target_level,
                "school_or_college": payload.school_or_college,
                "subjects_needed": payload.subjects_needed,
                "learning_mode": payload.mode,
                "city": payload.city.strip(),
                "monthly_budget": payload.monthly_budget,
                "plan_name": payload.plan,
                "status": payload.status,
            }
        )
        loaded = self.student_repo.get_by_id_with_user(profile.id)
        return self._to_student_response(loaded or profile)

    def update_student(
        self,
        profile_id: int,
        payload: AdminStudentUpdate,
    ) -> AdminStudentResponse:
        profile = self.student_repo.get_by_id_with_user(profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found.",
            )

        user_updates: dict = {}
        if payload.name is not None:
            user_updates["full_name"] = payload.name.strip()
        if payload.mobile is not None:
            user_updates["mobile"] = payload.mobile.strip() or None
        if payload.status is not None:
            user_updates["is_active"] = payload.status != StudentStatus.SUSPENDED
        if user_updates:
            self.user_repo.update(profile.user, user_updates)

        profile_updates: dict = {}
        field_map = {
            "target_level": payload.target_level,
            "school_or_college": payload.school_or_college,
            "subjects_needed": payload.subjects_needed,
            "learning_mode": payload.mode,
            "city": payload.city.strip() if payload.city is not None else None,
            "monthly_budget": payload.monthly_budget,
            "plan_name": payload.plan,
            "status": payload.status,
        }
        for key, val in field_map.items():
            if val is not None:
                profile_updates[key] = val

        if profile_updates:
            self.student_repo.update(profile, profile_updates)

        refreshed = self.student_repo.get_by_id_with_user(profile_id)
        return self._to_student_response(refreshed or profile)

    def delete_student(self, profile_id: int) -> None:
        profile = self.student_repo.get_by_id_with_user(profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found.",
            )
        self.user_repo.delete(profile.user)
