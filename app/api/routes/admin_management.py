from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import RoleChecker, get_db
from app.models.student_profile import StudentStatus
from app.models.tutor_profile import VerificationStatus
from app.models.user import User, UserRole
from app.schemas.admin_management import (
    AdminStudentCreate,
    AdminStudentResponse,
    AdminStudentUpdate,
    AdminTutorCreate,
    AdminTutorResponse,
    AdminTutorUpdate,
)
from app.schemas.base import MessageResponse
from app.services.admin_management_service import AdminManagementService

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Admin Management"],
    dependencies=[Depends(RoleChecker([UserRole.ADMIN]))],
)


@router.get("/tutors", response_model=list[AdminTutorResponse])
def list_tutors(
    status_filter: VerificationStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AdminTutorResponse]:
    return AdminManagementService(db).list_tutors(
        status_filter=status_filter,
        search=search,
    )


@router.post(
    "/tutors",
    response_model=AdminTutorResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tutor(
    payload: AdminTutorCreate,
    db: Session = Depends(get_db),
) -> AdminTutorResponse:
    return AdminManagementService(db).create_tutor(payload)


@router.patch("/tutors/{tutor_id}", response_model=AdminTutorResponse)
def update_tutor(
    tutor_id: int,
    payload: AdminTutorUpdate,
    db: Session = Depends(get_db),
) -> AdminTutorResponse:
    return AdminManagementService(db).update_tutor(tutor_id, payload)


@router.delete("/tutors/{tutor_id}", response_model=MessageResponse)
def delete_tutor(
    tutor_id: int,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AdminManagementService(db).delete_tutor(tutor_id)
    return MessageResponse(message="Tutor deleted successfully.")


@router.get("/students", response_model=list[AdminStudentResponse])
def list_students(
    status_filter: StudentStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AdminStudentResponse]:
    return AdminManagementService(db).list_students(
        status_filter=status_filter,
        search=search,
    )


@router.post(
    "/students",
    response_model=AdminStudentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_student(
    payload: AdminStudentCreate,
    db: Session = Depends(get_db),
) -> AdminStudentResponse:
    return AdminManagementService(db).create_student(payload)


@router.patch("/students/{student_id}", response_model=AdminStudentResponse)
def update_student(
    student_id: int,
    payload: AdminStudentUpdate,
    db: Session = Depends(get_db),
) -> AdminStudentResponse:
    return AdminManagementService(db).update_student(student_id, payload)


@router.delete("/students/{student_id}", response_model=MessageResponse)
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AdminManagementService(db).delete_student(student_id)
    return MessageResponse(message="Student deleted successfully.")
