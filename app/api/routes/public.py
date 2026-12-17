from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.student_repository import StudentRepository
from app.repositories.tutor_repository import TutorRepository
from app.schemas.base import BaseSchema
from app.schemas.student_discovery import PublicStudentItem
from app.schemas.tutor import PublicTutorItem
from app.services.student_discovery_service import StudentDiscoveryService
from app.services.tutor_discovery_service import TutorDiscoveryService

router = APIRouter(prefix="/api/v1/public", tags=["Public"])


class PublicHighlightsResponse(BaseSchema):
    """Public landing-page showcase data from verified tutors & active students."""

    mentors: list[PublicTutorItem]
    students: list[PublicStudentItem]


@router.get("/highlights", response_model=PublicHighlightsResponse)
def get_public_highlights(
    limit: int = Query(default=10, ge=1, le=20),
    db: Session = Depends(get_db),
) -> PublicHighlightsResponse:
    tutor_rows, _ = TutorRepository(db).list_verified_tutors(
        sort_by="experience_high", page=1, per_page=limit
    )
    student_rows, _ = StudentRepository(db).list_active_students(
        sort_by="budget_high", page=1, per_page=limit
    )
    return PublicHighlightsResponse(
        mentors=[TutorDiscoveryService._to_public_item(r) for r in tutor_rows],
        students=[StudentDiscoveryService._to_public_item(r) for r in student_rows],
    )
