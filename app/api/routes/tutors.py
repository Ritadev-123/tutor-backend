from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import RoleChecker, get_current_user, get_db
from app.models.user import User, UserRole
from app.schemas.tutor import (
    PaginatedTutorsResponse,
    PublicTutorItem,
    TutorFilterOptionsResponse,
)
from app.services.tutor_discovery_service import TutorDiscoveryService

router = APIRouter(
    prefix="/api/v1/tutors",
    tags=["Tutors"],
    dependencies=[Depends(RoleChecker([UserRole.STUDENT, UserRole.TEACHER]))],
)


@router.get("", response_model=PaginatedTutorsResponse)
def list_tutors(
    search: str | None = Query(default=None),
    subjects: list[str] | None = Query(default=None),
    min_experience: int | None = Query(default=None, ge=0),
    teaching_mode: str | None = Query(default=None),
    level: str | None = Query(default=None),
    billing_mode: str = Query(default="hourly", pattern="^(hourly|monthly)$"),
    max_budget: int | None = Query(default=None, ge=0),
    sort_by: str = Query(
        default="best_match",
        pattern="^(best_match|fee_low|fee_high|experience_high|newest)$",
    ),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedTutorsResponse:
    return TutorDiscoveryService(db).list_tutors(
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
        current_user=current_user,
    )


@router.get("/filters", response_model=TutorFilterOptionsResponse)
def get_tutor_filters(
    db: Session = Depends(get_db),
) -> TutorFilterOptionsResponse:
    return TutorDiscoveryService(db).get_filter_options()


@router.get("/{tutor_id}", response_model=PublicTutorItem)
def get_tutor_detail(
    tutor_id: int,
    db: Session = Depends(get_db),
) -> PublicTutorItem:
    return TutorDiscoveryService(db).get_tutor(tutor_id)
