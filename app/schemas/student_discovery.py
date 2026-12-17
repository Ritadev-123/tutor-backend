from pydantic import Field

from app.models.student_profile import StudentStatus
from app.schemas.base import BaseSchema
from app.schemas.tutor import FilterChoice, IntFilterChoice


class StudentChipOption(BaseSchema):
    """Quick filter chip with live DB count."""

    id: str
    label: str
    count: int
    kind: str = "all"  # "all" | "subject" | "mode"
    value: str = ""


class PublicStudentItem(BaseSchema):
    """Active student summary returned for Tutor discovery."""

    id: int
    user_id: int
    full_name: str
    avatar_url: str | None = None
    target_level: str = ""
    school_or_college: str | None = None
    subjects_needed: list[str] = Field(default_factory=list)
    learning_mode: str = "Online"
    city: str = ""
    monthly_budget: str | None = None
    preferred_timing: str | None = None
    bio: str | None = None
    plan_name: str = "Free"
    status: StudentStatus


class PaginatedStudentsResponse(BaseSchema):
    """Paginated response for active students listing."""

    items: list[PublicStudentItem]
    total: int
    page: int
    per_page: int
    total_pages: int


class StudentFilterOptionsResponse(BaseSchema):
    """Dynamic filter, chip, and sort options derived from active students in DB."""

    subjects: list[str] = Field(default_factory=list)
    levels: list[str] = Field(default_factory=list)
    learning_modes: list[str] = Field(default_factory=list)
    cities: list[str] = Field(default_factory=list)
    budget_options: list[IntFilterChoice] = Field(default_factory=list)
    sort_options: list[FilterChoice] = Field(default_factory=list)
    chips: list[StudentChipOption] = Field(default_factory=list)
