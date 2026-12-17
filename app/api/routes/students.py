from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import RoleChecker, get_current_user, get_db
from app.models.user import User, UserRole
from app.schemas.student_discovery import (
    PaginatedStudentsResponse,
    PublicStudentItem,
    StudentFilterOptionsResponse,
)
from app.services.student_discovery_service import StudentDiscoveryService

router = APIRouter(
    prefix="/api/v1/students",
    tags=["Students"],
    dependencies=[Depends(RoleChecker([UserRole.TEACHER, UserRole.STUDENT]))],
)


@router.get("", response_model=PaginatedStudentsResponse)
def list_students(
    search: str | None = Query(default=None),
    subjects: list[str] | None = Query(default=None),
    level: str | None = Query(default=None),
    learning_mode: str | None = Query(default=None),
    min_budget: int | None = Query(default=None, ge=0),
    sort_by: str = Query(
        default="best_match",
        pattern="^(best_match|budget_high|budget_low|newest)$",
    ),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedStudentsResponse:
    return StudentDiscoveryService(db).list_students(
        search=search,
        subjects=subjects,
        level=level,
        learning_mode=learning_mode,
        min_budget=min_budget,
        sort_by=sort_by,
        page=page,
        per_page=per_page,
        current_user=current_user,
    )


@router.get("/filters", response_model=StudentFilterOptionsResponse)
def get_student_filters(
    db: Session = Depends(get_db),
) -> StudentFilterOptionsResponse:
    return StudentDiscoveryService(db).get_filter_options()


@router.get("/{student_id}", response_model=PublicStudentItem)
def get_student_detail(
    student_id: int,
    db: Session = Depends(get_db),
) -> PublicStudentItem:
    return StudentDiscoveryService(db).get_student(student_id)
