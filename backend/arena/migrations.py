"""Ejecución de las migraciones de Alembic."""

from alembic import command
from alembic.config import Config

from .config import BASE_DIR, settings


def run_migrations() -> None:
    config = Config(str(BASE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BASE_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
    command.upgrade(config, "head")
