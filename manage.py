from pathlib import Path
import sys

from alembic import command
from alembic.config import Config
import click
from sqlalchemy import text

from app.core.config import settings
from app.core.database import Base, db_manager
import app.models  # noqa: F401
from app.seeders import DatabaseSeeder


def _get_alembic_config() -> Config:
    ini_path = Path(__file__).resolve().parent / "alembic.ini"
    cfg = Config(str(ini_path))
    cfg.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
    return cfg


def _run_seeders() -> None:
    with db_manager.session_factory() as db:
        DatabaseSeeder().run(db)
    click.secho("Database seeding completed successfully.", fg="green")


@click.group()
def cli() -> None:
    """TutionWorld Backend CLI (Laravel-style database & migration commands)."""


@cli.command("migrate")
def migrate() -> None:
    """Run all pending Alembic migrations (alembic upgrade head)."""
    click.echo("Running migrations...")
    command.upgrade(_get_alembic_config(), "head")
    click.secho("Migrations completed successfully.", fg="green")


@cli.command("db:seed")
def db_seed() -> None:
    """Seed the database using DatabaseSeeder."""
    click.echo("Seeding database...")
    _run_seeders()


@cli.command("migrate:fresh")
@click.option("--seed", is_flag=True, help="Seed the database after fresh migration.")
@click.option(
    "--force",
    is_flag=True,
    help="Force execution when APP_ENV is production.",
)
def migrate_fresh(seed: bool, force: bool) -> None:
    """Drop all tables, re-run all migrations, and optionally seed."""
    if settings.is_production and not force:
        click.secho(
            "Refusing to run migrate:fresh in production without --force.",
            fg="red",
        )
        sys.exit(1)

    click.echo("Dropping all tables...")
    Base.metadata.drop_all(bind=db_manager.engine)
    with db_manager.engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
        if db_manager.engine.dialect.name == "postgresql":
            conn.execute(text("DROP TYPE IF EXISTS user_role CASCADE"))

    click.echo("Running fresh migrations...")
    command.upgrade(_get_alembic_config(), "head")
    click.secho("Fresh migrations completed successfully.", fg="green")

    if seed:
        click.echo("Seeding database...")
        _run_seeders()


if __name__ == "__main__":
    cli()
