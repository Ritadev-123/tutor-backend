from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any

from fastapi import Response
import jwt
from pwdlib import PasswordHash

from app.core.config import settings


class PasswordManager:
    """Handles password hashing, verification, and strength validation."""

    _hasher = PasswordHash.recommended()

    @classmethod
    def hash_password(cls, plain_password: str) -> str:
        return cls._hasher.hash(plain_password)

    @classmethod
    def verify_password(cls, plain_password: str, hashed_password: str) -> bool:
        try:
            return cls._hasher.verify(plain_password, hashed_password)
        except Exception:
            return False

    @staticmethod
    def validate_strength(password: str) -> None:
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if not any(ch.isalpha() for ch in password) or not any(
            ch.isdigit() for ch in password
        ):
            raise ValueError(
                "Password must contain at least one letter and one number."
            )


class TokenManager:
    """Creates and decodes JWT access tokens and password-reset tokens."""

    @staticmethod
    def create_access_token(
        user_id: int,
        role: str,
        expires_delta: timedelta | None = None,
    ) -> str:
        now = datetime.now(timezone.utc)
        expire = now + (
            expires_delta
            if expires_delta is not None
            else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        payload: dict[str, Any] = {
            "sub": str(user_id),
            "role": role,
            "type": "access",
            "iat": now,
            "exp": expire,
        }
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    @staticmethod
    def decode_access_token(token: str) -> dict[str, Any]:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        if payload.get("type") != "access" or "sub" not in payload:
            raise jwt.InvalidTokenError("Invalid access token payload.")
        return payload

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @classmethod
    def generate_reset_token(cls) -> tuple[str, str]:
        raw_token = secrets.token_urlsafe(32)
        return raw_token, cls.hash_token(raw_token)


class CookieManager:
    """Centralized HttpOnly cookie management for authentication."""

    @staticmethod
    def set_auth_cookie(
        response: Response,
        token: str,
        cookie_name: str | None = None,
    ) -> None:
        response.set_cookie(
            key=cookie_name or settings.COOKIE_NAME,
            value=token,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            path="/",
        )

    @staticmethod
    def clear_auth_cookie(
        response: Response,
        cookie_name: str | None = None,
    ) -> None:
        response.delete_cookie(
            key=cookie_name or settings.COOKIE_NAME,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
            path="/",
        )
