from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import PasswordManager, TokenManager
from app.models.student_profile import StudentStatus
from app.models.tutor_profile import VerificationStatus
from app.models.user import User, UserRole
from app.repositories.password_reset_repository import PasswordResetRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.tutor_repository import TutorRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    MyProfileResponse,
    MyProfileUpdateRequest,
    RegisterRequest,
)
from app.services.base import BaseService
from app.services.media_service import MediaService


class AuthService(BaseService[User, UserRepository]):
    """Encapsulates registration, cookie login, password flows, and avatars."""

    def __init__(self, db: Session, media_service: MediaService | None = None) -> None:
        super().__init__(UserRepository(db))
        self.reset_repo = PasswordResetRepository(db)
        self.media_service = media_service or MediaService()

    def register_user(self, payload: RegisterRequest) -> User:
        if payload.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin accounts cannot be created via public registration.",
            )

        normalized_email = payload.email.strip().lower()
        if self.repository.get_by_email(normalized_email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        clean_mobile = payload.mobile.strip() if payload.mobile else None
        if clean_mobile and self.repository.get_by_mobile(clean_mobile):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this mobile number already exists.",
            )

        try:
            PasswordManager.validate_strength(payload.password)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            ) from exc

        user = self.repository.create(
            {
                "full_name": payload.full_name.strip(),
                "email": normalized_email,
                "mobile": clean_mobile,
                "dob": payload.dob,
                "gender": payload.gender.strip() if payload.gender else None,
                "password_hash": PasswordManager.hash_password(payload.password),
                "role": payload.role,
                "is_active": True,
                "is_verified": False,
            }
        )

        clean_subjects = [s.strip() for s in payload.subjects if s.strip()]
        clean_city = payload.city.strip()
        clean_qual_or_school = (
            payload.school_or_qualification.strip()
            if payload.school_or_qualification
            else None
        )
        clean_timing = (
            payload.preferred_timing.strip() if payload.preferred_timing else None
        )

        if payload.role == UserRole.TEACHER:
            TutorRepository(self.repository.db).create(
                {
                    "user_id": user.id,
                    "headline": clean_qual_or_school or payload.target_level,
                    "target_level": payload.target_level,
                    "qualification": clean_qual_or_school,
                    "experience_years": payload.experience_years,
                    "subjects": clean_subjects,
                    "teaching_mode": payload.mode,
                    "city": clean_city,
                    "hourly_fee": payload.hourly_fee,
                    "monthly_fee": payload.monthly_fee,
                    "preferred_timing": clean_timing,
                    "verification_status": VerificationStatus.PENDING,
                    "plan_name": "None",
                }
            )
        elif payload.role == UserRole.STUDENT:
            StudentRepository(self.repository.db).create(
                {
                    "user_id": user.id,
                    "target_level": payload.target_level,
                    "school_or_college": clean_qual_or_school,
                    "subjects_needed": clean_subjects,
                    "learning_mode": payload.mode,
                    "city": clean_city,
                    "monthly_budget": payload.monthly_budget,
                    "preferred_timing": clean_timing,
                    "status": StudentStatus.ACTIVE,
                    "plan_name": "Free",
                }
            )

        return user

    def authenticate_user(
        self,
        email: str,
        password: str,
        *,
        allowed_roles: set[UserRole] | None = None,
    ) -> tuple[User, str]:
        user = self.repository.get_by_email(email)
        if not user or not PasswordManager.verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account has been deactivated.",
            )

        if allowed_roles is not None and user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied for this portal.",
            )

        user = self.repository.touch_last_login(user)
        token = TokenManager.create_access_token(
            user_id=user.id,
            role=user.role.value,
        )
        return user, token

    def change_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
    ) -> None:
        if not PasswordManager.verify_password(current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )

        if current_password == new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from the current password.",
            )

        try:
            PasswordManager.validate_strength(new_password)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            ) from exc

        self.repository.update_password(
            user, PasswordManager.hash_password(new_password)
        )

    def request_password_reset(self, email: str) -> tuple[User, str] | None:
        user = self.repository.get_by_email(email)
        if not user or not user.is_active:
            return None

        self.reset_repo.invalidate_active_tokens(user.id)
        raw_token, token_hash = TokenManager.generate_reset_token()
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.RESET_TOKEN_EXPIRE_MINUTES
        )
        self.reset_repo.create(
            {
                "user_id": user.id,
                "token_hash": token_hash,
                "expires_at": expires_at,
                "is_used": False,
            }
        )
        return user, raw_token

    def reset_password(self, raw_token: str, new_password: str) -> None:
        token_hash = TokenManager.hash_token(raw_token)
        token_record = self.reset_repo.get_valid_token(token_hash)
        if not token_record:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token.",
            )

        user = self.repository.get_by_id(token_record.user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User account is unavailable.",
            )

        try:
            PasswordManager.validate_strength(new_password)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            ) from exc

        self.repository.update_password(
            user, PasswordManager.hash_password(new_password)
        )
        self.reset_repo.mark_used(token_record)

    async def update_avatar(self, user: User, file: UploadFile) -> User:
        old_avatar = user.avatar_url
        new_avatar_url = await self.media_service.save_avatar(file)
        updated_user = self.repository.update_avatar(user, new_avatar_url)
        self.media_service.delete_avatar(old_avatar)
        return updated_user

    def remove_avatar(self, user: User) -> User:
        old_avatar = user.avatar_url
        updated_user = self.repository.update_avatar(user, None)
        self.media_service.delete_avatar(old_avatar)
        return updated_user

    def get_my_profile(self, user: User) -> MyProfileResponse:
        if user.role == UserRole.TEACHER:
            tutor_repo = TutorRepository(self.repository.db)
            profile = tutor_repo.get_by_user_id(user.id)
            if not profile:
                profile = tutor_repo.create({"user_id": user.id})
            return MyProfileResponse(
                full_name=user.full_name,
                email=user.email,
                mobile=user.mobile,
                role=user.role,
                avatar_url=user.avatar_url,
                headline_or_level=profile.headline or profile.qualification or "",
                subjects=profile.subjects or [],
                bio=profile.bio,
                city=profile.city,
                mode=profile.teaching_mode,
            )

        if user.role == UserRole.STUDENT:
            student_repo = StudentRepository(self.repository.db)
            profile = student_repo.get_by_user_id(user.id)
            if not profile:
                profile = student_repo.create({"user_id": user.id})
            return MyProfileResponse(
                full_name=user.full_name,
                email=user.email,
                mobile=user.mobile,
                role=user.role,
                avatar_url=user.avatar_url,
                headline_or_level=profile.target_level,
                subjects=profile.subjects_needed or [],
                bio=profile.bio,
                city=profile.city,
                mode=profile.learning_mode,
            )

        return MyProfileResponse(
            full_name=user.full_name,
            email=user.email,
            mobile=user.mobile,
            role=user.role,
            avatar_url=user.avatar_url,
        )

    def update_my_profile(
        self,
        user: User,
        payload: MyProfileUpdateRequest,
    ) -> MyProfileResponse:
        user_updates: dict = {}
        if payload.full_name is not None:
            user_updates["full_name"] = payload.full_name.strip()
        if payload.mobile is not None:
            clean_mobile = payload.mobile.strip() or None
            if clean_mobile:
                existing = self.repository.get_by_mobile(clean_mobile)
                if existing and existing.id != user.id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="An account with this mobile number already exists.",
                    )
            user_updates["mobile"] = clean_mobile

        if user_updates:
            user = self.repository.update(user, user_updates)

        if user.role == UserRole.TEACHER:
            tutor_repo = TutorRepository(self.repository.db)
            profile = tutor_repo.get_by_user_id(user.id)
            if not profile:
                profile = tutor_repo.create({"user_id": user.id})
            updates: dict = {}
            if payload.headline_or_level is not None:
                updates["headline"] = payload.headline_or_level.strip()
            if payload.subjects is not None:
                updates["subjects"] = payload.subjects
            if payload.bio is not None:
                updates["bio"] = payload.bio.strip() or None
            if payload.city is not None:
                updates["city"] = payload.city.strip()
            if payload.mode is not None:
                updates["teaching_mode"] = payload.mode
            if updates:
                tutor_repo.update(profile, updates)

        elif user.role == UserRole.STUDENT:
            student_repo = StudentRepository(self.repository.db)
            profile = student_repo.get_by_user_id(user.id)
            if not profile:
                profile = student_repo.create({"user_id": user.id})
            updates = {}
            if payload.headline_or_level is not None:
                updates["target_level"] = payload.headline_or_level.strip()
            if payload.subjects is not None:
                updates["subjects_needed"] = payload.subjects
            if payload.bio is not None:
                updates["bio"] = payload.bio.strip() or None
            if payload.city is not None:
                updates["city"] = payload.city.strip()
            if payload.mode is not None:
                updates["learning_mode"] = payload.mode
            if updates:
                student_repo.update(profile, updates)

        return self.get_my_profile(user)
