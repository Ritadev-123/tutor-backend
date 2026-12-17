from datetime import datetime

from pydantic import Field

from app.models.connection_request import ConnectionStatus
from app.schemas.base import BaseSchema


class ConnectionCreateRequest(BaseSchema):
    """Payload to initiate a Student-Tutor connection request."""

    tutor_id: int | None = None
    student_id: int | None = None
    billing_mode: str = Field(default="hourly", pattern="^(hourly|monthly)$")
    preferred_slot: str | None = Field(default=None, max_length=120)
    goal_note: str | None = Field(default=None, max_length=1500)


class ConnectionStatusUpdate(BaseSchema):
    """Payload to update a connection request status."""

    status: ConnectionStatus


class ConnectionResponse(BaseSchema):
    """Serialized connection request with counterparty summary."""

    id: int
    student_id: int
    tutor_id: int
    initiated_by: str
    billing_mode: str
    preferred_slot: str | None = None
    goal_note: str | None = None
    status: ConnectionStatus
    created_at: datetime
    student_name: str
    student_avatar_url: str | None = None
    student_city: str = ""
    student_level: str = ""
    tutor_name: str
    tutor_avatar_url: str | None = None
    tutor_city: str = ""
    tutor_hourly_fee: int = 0
    tutor_monthly_fee: int = 0
