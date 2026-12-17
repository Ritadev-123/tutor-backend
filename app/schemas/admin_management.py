from datetime import datetime

from pydantic import EmailStr, Field

from app.models.student_profile import StudentStatus
from app.models.tutor_profile import VerificationStatus
from app.schemas.base import BaseSchema


class AdminTutorResponse(BaseSchema):
    id: int
    user_id: int
    name: str
    email: EmailStr
    mobile: str | None = None
    avatar_url: str | None = None
    headline: str | None = None
    qualification: str | None = None
    experience_years: int = 0
    subjects: list[str] = Field(default_factory=list)
    mode: str
    city: str
    hourly_fee: int = 0
    monthly_fee: int = 0
    plan: str
    status: VerificationStatus
    joined_at: datetime


class AdminTutorCreate(BaseSchema):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    mobile: str | None = Field(default=None, max_length=20)
    password: str = Field(default="Password@123", min_length=8, max_length=128)
    headline: str | None = Field(default=None, max_length=200)
    qualification: str | None = Field(default=None, max_length=180)
    experience_years: int = Field(default=0, ge=0, le=60)
    subjects: list[str] = Field(default_factory=list)
    mode: str = Field(default="Online", max_length=40)
    city: str = Field(default="", max_length=100)
    hourly_fee: int = Field(default=0, ge=0)
    monthly_fee: int = Field(default=0, ge=0)
    plan: str = Field(default="None", max_length=50)
    status: VerificationStatus = VerificationStatus.PENDING


class AdminTutorUpdate(BaseSchema):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    mobile: str | None = Field(default=None, max_length=20)
    headline: str | None = Field(default=None, max_length=200)
    qualification: str | None = Field(default=None, max_length=180)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    subjects: list[str] | None = None
    mode: str | None = Field(default=None, max_length=40)
    city: str | None = Field(default=None, max_length=100)
    hourly_fee: int | None = Field(default=None, ge=0)
    monthly_fee: int | None = Field(default=None, ge=0)
    plan: str | None = Field(default=None, max_length=50)
    status: VerificationStatus | None = None


class AdminStudentResponse(BaseSchema):
    id: int
    user_id: int
    name: str
    email: EmailStr
    mobile: str | None = None
    avatar_url: str | None = None
    target_level: str
    school_or_college: str | None = None
    subjects_needed: list[str] = Field(default_factory=list)
    mode: str
    city: str
    monthly_budget: str | None = None
    plan: str
    status: StudentStatus
    joined_at: datetime


class AdminStudentCreate(BaseSchema):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    mobile: str | None = Field(default=None, max_length=20)
    password: str = Field(default="Password@123", min_length=8, max_length=128)
    target_level: str = Field(default="Class 12", max_length=120)
    school_or_college: str | None = Field(default=None, max_length=200)
    subjects_needed: list[str] = Field(default_factory=list)
    mode: str = Field(default="Online", max_length=40)
    city: str = Field(default="", max_length=100)
    monthly_budget: str | None = Field(default=None, max_length=80)
    plan: str = Field(default="Free", max_length=50)
    status: StudentStatus = StudentStatus.ACTIVE


class AdminStudentUpdate(BaseSchema):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    mobile: str | None = Field(default=None, max_length=20)
    target_level: str | None = Field(default=None, max_length=120)
    school_or_college: str | None = Field(default=None, max_length=200)
    subjects_needed: list[str] | None = None
    mode: str | None = Field(default=None, max_length=40)
    city: str | None = Field(default=None, max_length=100)
    monthly_budget: str | None = Field(default=None, max_length=80)
    plan: str | None = Field(default=None, max_length=50)
    status: StudentStatus | None = None
