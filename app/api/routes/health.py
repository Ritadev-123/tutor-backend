from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.database import db_manager
from app.schemas.base import HealthResponse, MessageResponse

router = APIRouter(tags=["Health"])


@router.get("/", response_model=MessageResponse)
def home() -> MessageResponse:
    return MessageResponse(
        message="TutionWorld Backend is running!",
        status="success",
    )


@router.get("/health", response_model=HealthResponse)
def health():
    db_ok, error = db_manager.check_connection()
    if not db_ok:
        payload = HealthResponse(
            status="unhealthy",
            database="disconnected",
            detail=error,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )
    return HealthResponse(status="healthy", database="connected")
