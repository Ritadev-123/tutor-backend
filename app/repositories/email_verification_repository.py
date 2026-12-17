from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.email_verification import EmailVerificationToken
from app.repositories.base import BaseRepository


class EmailVerificationRepository(BaseRepository[EmailVerificationToken]):
    """Data-access layer for email verification tokens."""

    def __init__(self, db: Session) -> None:
        super().__init__(EmailVerificationToken, db)

    def invalidate_active_tokens(self, user_id: int) -> None:
        """Mark all existing unused verification tokens for a user as used."""
        (
            self.db.query(EmailVerificationToken)
            .filter(
                EmailVerificationToken.user_id == user_id,
                EmailVerificationToken.is_used.is_(False),
            )
            .update({"is_used": True}, synchronize_session=False)
        )
        self.db.commit()

    def get_valid_token(self, token_hash: str) -> EmailVerificationToken | None:
        """Return an unused, non-expired verification token matching token_hash."""
        now = datetime.now(timezone.utc)
        return (
            self.db.query(EmailVerificationToken)
            .filter(
                EmailVerificationToken.token_hash == token_hash,
                EmailVerificationToken.is_used.is_(False),
                EmailVerificationToken.expires_at > now,
            )
            .first()
        )

    def mark_used(self, token_record: EmailVerificationToken) -> EmailVerificationToken:
        """Mark a verification token as used."""
        token_record.is_used = True
        self.db.commit()
        self.db.refresh(token_record)
        return token_record
