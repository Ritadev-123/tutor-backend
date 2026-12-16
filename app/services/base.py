from typing import Any, Generic, TypeVar

from app.models.base import BaseModel
from app.repositories.base import BaseRepository

ModelT = TypeVar("ModelT", bound=BaseModel)
RepoT = TypeVar("RepoT", bound=BaseRepository[Any])


class BaseService(Generic[ModelT, RepoT]):
    """Generic OOP service layer wrapping a repository instance."""

    def __init__(self, repository: RepoT) -> None:
        self.repository = repository

    def get_by_id(self, record_id: int) -> ModelT | None:
        return self.repository.get_by_id(record_id)

    def list_items(self, skip: int = 0, limit: int = 100) -> list[ModelT]:
        return self.repository.get_all(skip=skip, limit=limit)

    def create_item(self, data: dict[str, Any]) -> ModelT:
        return self.repository.create(data)

    def update_item(self, instance: ModelT, data: dict[str, Any]) -> ModelT:
        return self.repository.update(instance, data)

    def delete_item(self, instance: ModelT) -> None:
        self.repository.delete(instance)
