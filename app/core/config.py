import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Centralized application configuration loaded from environment variables."""

    def __init__(self) -> None:
        self.APP_NAME: str = (
            os.getenv("APP_NAME") or os.getenv("PROJECT_NAME") or "TutionWorld API"
        )
        self.APP_ENV: str = os.getenv("APP_ENV", "development")
        self.DEBUG: bool = os.getenv("DEBUG", "true").lower() in ("1", "true", "yes")
        self.HOST: str = os.getenv("HOST", "0.0.0.0")
        self.PORT: int = int(os.getenv("PORT", "8000"))

        self.DATABASE_URL: str = os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/rita_tutor",
        )

        raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001")
        self.CORS_ORIGINS: list[str] = [
            origin.strip() for origin in raw_origins.split(",") if origin.strip()
        ]
        self.FRONTEND_URL: str = os.getenv(
            "FRONTEND_URL", "http://localhost:3000"
        ).rstrip("/")

        # SMTP Email Settings (supports both SMTP_PASSWORD/SMTP_PASS and SMTP_FROM_EMAIL/MAIL_FROM)
        self.SMTP_HOST: str = os.getenv("SMTP_HOST", "")
        self.SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
        self.SMTP_USER: str = os.getenv("SMTP_USER", "")
        self.SMTP_PASSWORD: str = (
            os.getenv("SMTP_PASSWORD") or os.getenv("SMTP_PASS") or ""
        )
        self.SMTP_FROM_EMAIL: str = (
            os.getenv("SMTP_FROM_EMAIL")
            or os.getenv("MAIL_FROM")
            or self.SMTP_USER
            or "no-reply@tutionworld.com"
        )
        self.SMTP_FROM_NAME: str = os.getenv("SMTP_FROM_NAME", "TutionWorld")
        raw_tls = os.getenv("SMTP_USE_TLS") or os.getenv("SMTP_SECURE") or "true"
        self.SMTP_USE_TLS: bool = raw_tls.lower() in ("1", "true", "yes")

        # Security / JWT & Cookie Settings
        self.SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
        self.ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
        )
        self.COOKIE_NAME: str = os.getenv("COOKIE_NAME", "access_token")
        self.ADMIN_COOKIE_NAME: str = os.getenv(
            "ADMIN_COOKIE_NAME", "admin_access_token"
        )
        self.COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "false").lower() in (
            "1",
            "true",
            "yes",
        )
        self.COOKIE_SAMESITE: str = os.getenv("COOKIE_SAMESITE", "lax")
        self.RESET_TOKEN_EXPIRE_MINUTES: int = int(
            os.getenv("RESET_TOKEN_EXPIRE_MINUTES", "15")
        )
        self.VERIFICATION_TOKEN_EXPIRE_HOURS: int = int(
            os.getenv("VERIFICATION_TOKEN_EXPIRE_HOURS", "24")
        )

        # Media / Avatar Upload Settings
        self.UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", "uploads"))
        self.MAX_AVATAR_SIZE_MB: int = int(os.getenv("MAX_AVATAR_SIZE_MB", "2"))

    @property
    def max_avatar_size_bytes(self) -> int:
        return self.MAX_AVATAR_SIZE_MB * 1024 * 1024

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


settings = Settings()
