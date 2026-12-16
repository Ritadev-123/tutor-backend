from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    """Shared Pydantic base schema with ORM attribute loading enabled."""

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseSchema):
    """Standard API status/message response."""

    message: str
    status: str = "success"


class HealthResponse(BaseSchema):
    """Health check response payload."""

    status: str
    database: str
    detail: str | None = None
