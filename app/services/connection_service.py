from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.connection_request import ConnectionRequest, ConnectionStatus
from app.models.user import User, UserRole
from app.repositories.connection_repository import ConnectionRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.tutor_repository import TutorRepository
from app.schemas.connection import (
    ConnectionCreateRequest,
    ConnectionResponse,
)
from app.services.base import BaseService


class ConnectionService(BaseService[ConnectionRequest, ConnectionRepository]):
    """OOP business logic for Student-Tutor connection requests."""

    def __init__(self, db: Session) -> None:
        super().__init__(ConnectionRepository(db))
        self.student_repo = StudentRepository(db)
        self.tutor_repo = TutorRepository(db)

    @staticmethod
    def _to_response(record: ConnectionRequest) -> ConnectionResponse:
        student = record.student
        tutor = record.tutor
        return ConnectionResponse(
            id=record.id,
            student_id=record.student_id,
            tutor_id=record.tutor_id,
            initiated_by=record.initiated_by,
            billing_mode=record.billing_mode,
            preferred_slot=record.preferred_slot,
            goal_note=record.goal_note,
            status=record.status,
            created_at=record.created_at,
            student_name=student.user.full_name,
            student_avatar_url=student.user.avatar_url,
            student_city=student.city,
            student_level=student.target_level,
            tutor_name=tutor.user.full_name,
            tutor_avatar_url=tutor.user.avatar_url,
            tutor_city=tutor.city,
            tutor_hourly_fee=tutor.hourly_fee,
            tutor_monthly_fee=tutor.monthly_fee,
        )

    def create_connection(
        self, current_user: User, payload: ConnectionCreateRequest
    ) -> ConnectionResponse:
        if current_user.role == UserRole.STUDENT:
            student = self.student_repo.get_by_user_id(current_user.id)
            if not student:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Student profile not found.",
                )
            if not payload.tutor_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="tutor_id is required.",
                )
            tutor = self.tutor_repo.get_verified_by_id(payload.tutor_id)
            if not tutor:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Verified tutor not found.",
                )
            initiated_by = "student"
        elif current_user.role == UserRole.TEACHER:
            tutor = self.tutor_repo.get_by_user_id(current_user.id)
            if not tutor:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Tutor profile not found.",
                )
            if not payload.student_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="student_id is required.",
                )
            student = self.student_repo.get_active_by_id(payload.student_id)
            if not student:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Active student not found.",
                )
            initiated_by = "teacher"
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only students and teachers can create connections.",
            )

        existing = self.repository.get_active_pair(student.id, tutor.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A connection request already exists with this user.",
            )

        created = self.repository.create(
            {
                "student_id": student.id,
                "tutor_id": tutor.id,
                "initiated_by": initiated_by,
                "billing_mode": payload.billing_mode,
                "preferred_slot": payload.preferred_slot.strip()
                if payload.preferred_slot
                else None,
                "goal_note": payload.goal_note.strip() if payload.goal_note else None,
                "status": ConnectionStatus.PENDING,
            }
        )
        loaded = self.repository.get_by_id_with_parties(created.id)
        assert loaded is not None
        return self._to_response(loaded)

    def list_my_connections(self, current_user: User) -> list[ConnectionResponse]:
        if current_user.role == UserRole.STUDENT:
            student = self.student_repo.get_by_user_id(current_user.id)
            if not student:
                return []
            rows = self.repository.list_for_student(student.id)
        elif current_user.role == UserRole.TEACHER:
            tutor = self.tutor_repo.get_by_user_id(current_user.id)
            if not tutor:
                return []
            rows = self.repository.list_for_tutor(tutor.id)
        else:
            return []
        return [self._to_response(row) for row in rows]

    def update_status(
        self,
        current_user: User,
        connection_id: int,
        new_status: ConnectionStatus,
    ) -> ConnectionResponse:
        record = self.repository.get_by_id_with_parties(connection_id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection request not found.",
            )

        is_student_owner = (
            current_user.role == UserRole.STUDENT
            and record.student.user_id == current_user.id
        )
        is_tutor_owner = (
            current_user.role == UserRole.TEACHER
            and record.tutor.user_id == current_user.id
        )
        if not (is_student_owner or is_tutor_owner):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to modify this connection.",
            )

        if new_status == ConnectionStatus.CANCELLED:
            is_sender = (
                (record.initiated_by == "student" and is_student_owner)
                or (record.initiated_by == "teacher" and is_tutor_owner)
            )
            if not is_sender:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the sender can cancel a pending request.",
                )
        elif new_status in (ConnectionStatus.ACCEPTED, ConnectionStatus.REJECTED):
            is_receiver = (
                (record.initiated_by == "student" and is_tutor_owner)
                or (record.initiated_by == "teacher" and is_student_owner)
            )
            if not is_receiver:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the recipient can accept or reject a request.",
                )

        self.repository.update(record, {"status": new_status})
        loaded = self.repository.get_by_id_with_parties(connection_id)
        assert loaded is not None
        return self._to_response(loaded)
