from abc import ABC, abstractmethod

from sqlalchemy.orm import Session


class BaseSeeder(ABC):
    """Abstract base class for all database seeders."""

    @abstractmethod
    def run(self, db: Session) -> None:
        """Execute seeding logic against the provided database session."""
