from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.password_reset import PasswordResetToken
from app.repositories.base import BaseRepository


class PasswordResetRepository(BaseRepository[PasswordResetToken]):
    """Repository for managing password reset tokens."""

    def __init__(self, db: Session) -> None:
        super().__init__(PasswordResetToken, db)

    def invalidate_active_tokens(self, user_id: int) -> None:
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.is_used.is_(False),
            )
            .values(is_used=True)
        )
        self.db.execute(stmt)
        self.db.commit()

    def get_valid_token(self, token_hash: str) -> PasswordResetToken | None:
        now = datetime.now(timezone.utc)
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.is_used.is_(False),
            PasswordResetToken.expires_at > now,
        )
        return self.db.scalar(stmt)

    def mark_used(self, token_record: PasswordResetToken) -> PasswordResetToken:
        return self.update(token_record, {"is_used": True})
