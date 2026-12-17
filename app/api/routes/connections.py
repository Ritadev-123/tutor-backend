from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import RoleChecker, get_current_user, get_db
from app.models.user import User, UserRole
from app.schemas.connection import (
    ConnectionCreateRequest,
    ConnectionResponse,
    ConnectionStatusUpdate,
)
from app.services.connection_service import ConnectionService

router = APIRouter(
    prefix="/api/v1/connections",
    tags=["Connections"],
    dependencies=[Depends(RoleChecker([UserRole.STUDENT, UserRole.TEACHER]))],
)


@router.post("", response_model=ConnectionResponse, status_code=status.HTTP_201_CREATED)
def create_connection(
    payload: ConnectionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConnectionResponse:
    return ConnectionService(db).create_connection(current_user, payload)


@router.get("/my", response_model=list[ConnectionResponse])
def list_my_connections(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConnectionResponse]:
    return ConnectionService(db).list_my_connections(current_user)


@router.patch("/{connection_id}/status", response_model=ConnectionResponse)
def update_connection_status(
    connection_id: int,
    payload: ConnectionStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConnectionResponse:
    return ConnectionService(db).update_status(
        current_user, connection_id, payload.status
    )
