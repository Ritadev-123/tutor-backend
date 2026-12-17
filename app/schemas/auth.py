from datetime import date, datetime

from pydantic import EmailStr, Field

from app.models.user import UserRole
from app.schemas.base import BaseSchema


class UserResponse(BaseSchema):
    """Public user profile returned by auth endpoints (excludes password_hash)."""

    id: int
    full_name: str
    email: EmailStr
    mobile: str | None = None
    role: UserRole
    avatar_url: str | None = None
    is_active: bool
    is_verified: bool
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class RegisterRequest(BaseSchema):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.STUDENT
    mobile: str | None = Field(default=None, max_length=20)
    dob: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    city: str = Field(default="", max_length=100)
    target_level: str = Field(default="Class 12", max_length=120)
    school_or_qualification: str | None = Field(default=None, max_length=200)
    experience_years: int = Field(default=0, ge=0, le=60)
    subjects: list[str] = Field(default_factory=list)
    mode: str = Field(default="Online", max_length=40)
    hourly_fee: int = Field(default=0, ge=0)
    monthly_fee: int = Field(default=0, ge=0)
    monthly_budget: str | None = Field(default=None, max_length=80)
    preferred_timing: str | None = Field(default=None, max_length=100)


class LoginRequest(BaseSchema):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ChangePasswordRequest(BaseSchema):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class ForgotPasswordRequest(BaseSchema):
    email: EmailStr


class ResetPasswordRequest(BaseSchema):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)


class AuthResponse(BaseSchema):
    message: str
    user: UserResponse


class MyProfileResponse(BaseSchema):
    """Unified profile payload for Student & Tutor profile page."""

    full_name: str
    email: EmailStr
    mobile: str | None = None
    role: UserRole
    avatar_url: str | None = None
    headline_or_level: str = ""
    subjects: list[str] = Field(default_factory=list)
    bio: str | None = None
    city: str = ""
    mode: str = "Online"
    dob: date | None = None
    gender: str | None = None
    target_level: str | None = None
    school_or_qualification: str | None = None
    experience_years: int | None = None
    hourly_fee: int | None = None
    monthly_fee: int | None = None
    monthly_budget: str | None = None
    preferred_timing: str | None = None


class MyProfileUpdateRequest(BaseSchema):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    mobile: str | None = Field(default=None, max_length=20)
    headline_or_level: str | None = Field(default=None, max_length=200)
    subjects: list[str] | None = None
    bio: str | None = Field(default=None, max_length=2000)
    city: str | None = Field(default=None, max_length=100)
    mode: str | None = Field(default=None, max_length=40)
    dob: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    target_level: str | None = Field(default=None, max_length=120)
    school_or_qualification: str | None = Field(default=None, max_length=200)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    hourly_fee: int | None = Field(default=None, ge=0)
    monthly_fee: int | None = Field(default=None, ge=0)
    monthly_budget: str | None = Field(default=None, max_length=80)
    preferred_timing: str | None = Field(default=None, max_length=100)


class VerifyEmailRequest(BaseSchema):
    token: str = Field(..., min_length=10, max_length=255)


class ResendVerificationRequest(BaseSchema):
    email: EmailStr
