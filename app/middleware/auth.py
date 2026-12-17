from fastapi import Request, status
from fastapi.responses import JSONResponse
import jwt
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.security import TokenManager


class AuthMiddleware(BaseHTTPMiddleware):
    """Extracts and validates JWT from portal-specific HttpOnly cookies."""

    PUBLIC_EXACT_PATHS: set[str] = {
        "/",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/logout",
        "/api/v1/auth/admin/login",
        "/api/v1/auth/admin/logout",
        "/api/v1/auth/forgot-password",
        "/api/v1/auth/reset-password",
        "/api/v1/auth/verify-email",
        "/api/v1/auth/resend-verification",
        "/api/v1/public/highlights",
    }

    PUBLIC_PREFIXES: tuple[str, ...] = ("/uploads/", "/docs/")
    ADMIN_PREFIXES: tuple[str, ...] = ("/api/v1/auth/admin", "/api/v1/admin")

    def _is_public_path(self, path: str) -> bool:
        if path in self.PUBLIC_EXACT_PATHS:
            return True
        return path.startswith(self.PUBLIC_PREFIXES)

    def _cookie_for_path(self, path: str) -> str:
        if path.startswith(self.ADMIN_PREFIXES):
            return settings.ADMIN_COOKIE_NAME
        return settings.COOKIE_NAME

    async def dispatch(self, request: Request, call_next):
        request.state.auth_user_id = None
        request.state.auth_role = None

        if request.method == "OPTIONS":
            return await call_next(request)

        cookie_name = self._cookie_for_path(request.url.path)
        token = request.cookies.get(cookie_name)
        if token:
            try:
                payload = TokenManager.decode_access_token(token)
                request.state.auth_user_id = int(payload["sub"])
                request.state.auth_role = payload.get("role")
            except (jwt.PyJWTError, ValueError, TypeError):
                request.state.auth_user_id = None
                request.state.auth_role = None

        if not self._is_public_path(request.url.path) and request.state.auth_user_id is None:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Authentication required."},
            )

        return await call_next(request)
