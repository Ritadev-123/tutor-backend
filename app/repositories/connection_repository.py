from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.connection_request import ConnectionRequest, ConnectionStatus
from app.models.student_profile import StudentProfile
from app.models.tutor_profile import TutorProfile
from app.repositories.base import BaseRepository


class ConnectionRepository(BaseRepository[ConnectionRequest]):
    """Data-access layer for Student-Tutor connection requests."""

    def __init__(self, db: Session) -> None:
        super().__init__(ConnectionRequest, db)

    def _base_with_parties(self):
        return select(ConnectionRequest).options(
            joinedload(ConnectionRequest.student).joinedload(StudentProfile.user),
            joinedload(ConnectionRequest.tutor).joinedload(TutorProfile.user),
        )

    def get_by_id_with_parties(self, connection_id: int) -> ConnectionRequest | None:
        stmt = self._base_with_parties().where(ConnectionRequest.id == connection_id)
        return self.db.scalar(stmt)

    def get_active_pair(
        self, student_id: int, tutor_id: int
    ) -> ConnectionRequest | None:
        stmt = select(ConnectionRequest).where(
            ConnectionRequest.student_id == student_id,
            ConnectionRequest.tutor_id == tutor_id,
            ConnectionRequest.status.in_(
                [ConnectionStatus.PENDING, ConnectionStatus.ACCEPTED]
            ),
        )
        return self.db.scalar(stmt)

    def list_for_student(self, student_id: int) -> list[ConnectionRequest]:
        stmt = (
            self._base_with_parties()
            .where(ConnectionRequest.student_id == student_id)
            .order_by(ConnectionRequest.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def list_for_tutor(self, tutor_id: int) -> list[ConnectionRequest]:
        stmt = (
            self._base_with_parties()
            .where(ConnectionRequest.tutor_id == tutor_id)
            .order_by(ConnectionRequest.id.desc())
        )
        return list(self.db.scalars(stmt).all())
