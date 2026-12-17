from pydantic import Field

from app.models.tutor_profile import VerificationStatus
from app.schemas.base import BaseSchema


class FilterChoice(BaseSchema):
    """String key-label option for dynamic filter/sort dropdowns."""

    value: str
    label: str


class IntFilterChoice(BaseSchema):
    """Numeric threshold-label option for budget/experience filters."""

    value: int
    label: str


class PublicTutorItem(BaseSchema):
    """Verified tutor summary returned for Student discovery."""

    id: int
    user_id: int
    full_name: str
    avatar_url: str | None = None
    headline: str | None = None
    qualification: str | None = None
    target_level: str | None = None
    experience_years: int = 0
    subjects: list[str] = Field(default_factory=list)
    teaching_mode: str = "Online"
    city: str = ""
    hourly_fee: int = 0
    monthly_fee: int = 0
    preferred_timing: str | None = None
    bio: str | None = None
    verification_status: VerificationStatus


class PaginatedTutorsResponse(BaseSchema):
    """Paginated response for verified tutors listing."""

    items: list[PublicTutorItem]
    total: int
    page: int
    per_page: int
    total_pages: int


class TutorFilterOptionsResponse(BaseSchema):
    """Dynamic filter and sort options derived from verified tutors in DB."""

    subjects: list[str] = Field(default_factory=list)
    levels: list[str] = Field(default_factory=list)
    teaching_modes: list[str] = Field(default_factory=list)
    cities: list[str] = Field(default_factory=list)
    fee_types: list[FilterChoice] = Field(default_factory=list)
    hourly_budgets: list[IntFilterChoice] = Field(default_factory=list)
    monthly_budgets: list[IntFilterChoice] = Field(default_factory=list)
    experience_options: list[IntFilterChoice] = Field(default_factory=list)
    sort_options: list[FilterChoice] = Field(default_factory=list)
