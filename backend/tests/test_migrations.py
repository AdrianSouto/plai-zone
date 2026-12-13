from sqlalchemy import create_engine, inspect

from arena.config import settings
from arena.migrations import run_migrations


def test_alembic_creates_the_schema(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setattr(settings, "database_url", url)

    run_migrations()

    inspector = inspect(create_engine(url))
    tables = set(inspector.get_table_names())
    assert {"alembic_version", "bots", "bot_stats", "matches", "match_games"} <= tables
