from sqlalchemy.orm import Session

from app.seeders.base import BaseSeeder
from app.seeders.user_seeder import UserSeeder


class DatabaseSeeder(BaseSeeder):
    """Master seeder orchestrating all registered seeders in order."""

    def __init__(self, seeders: list[BaseSeeder] | None = None) -> None:
        self.seeders = seeders or [UserSeeder()]

    def run(self, db: Session) -> None:
        for seeder in self.seeders:
            seeder.run(db)
