from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """User-specific database operations extending BaseRepository."""

    def __init__(self, db: Session) -> None:
        super().__init__(User, db)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.strip().lower())
        return self.db.scalar(stmt)

    def get_by_mobile(self, mobile: str) -> User | None:
        stmt = select(User).where(User.mobile == mobile.strip())
        return self.db.scalar(stmt)

    def update_password(self, user: User, new_password_hash: str) -> User:
        return self.update(user, {"password_hash": new_password_hash})

    def update_avatar(self, user: User, avatar_url: str | None) -> User:
        return self.update(user, {"avatar_url": avatar_url})

    def touch_last_login(self, user: User) -> User:
        return self.update(user, {"last_login_at": datetime.now(timezone.utc)})
