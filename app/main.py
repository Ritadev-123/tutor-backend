from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import (
    admin_management,
    auth,
    connections,
    health,
    public,
    students,
    tutors,
)
from app.core.config import settings
from app.core.database import db_manager
from app.middleware.auth import AuthMiddleware

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_ok, error = db_manager.check_connection()
    if db_ok:
        logger.info("Database connected successfully.")
    else:
        logger.error("Database connection failed: %s", error)
    yield
    db_manager.dispose()


def create_app() -> FastAPI:
    """Application factory for creating and configuring the FastAPI instance."""
    application = FastAPI(
        title=settings.APP_NAME,
        description="Backend API for TutionWorld",
        version="1.0.0",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    # AuthMiddleware runs inside CORSMiddleware so CORS headers apply to 401s too.
    application.add_middleware(AuthMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    application.mount(
        "/uploads",
        StaticFiles(directory=settings.UPLOAD_DIR),
        name="uploads",
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(admin_management.router)
    application.include_router(tutors.router)
    application.include_router(students.router)
    application.include_router(connections.router)
    application.include_router(public.router)
    return application


app = create_app()
