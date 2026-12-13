import os
import shutil
import tempfile
from pathlib import Path

TEST_ROOT = Path(tempfile.mkdtemp(prefix="hexarena-tests-"))
os.environ["ARENA_DATABASE_URL"] = f"sqlite:///{(TEST_ROOT / 'test.db').as_posix()}"
os.environ["ARENA_BOTS_DIR"] = str(TEST_ROOT / "bots")
os.environ["ARENA_SEED_HOUSE_BOT"] = "0"
os.environ["ARENA_BOT_VALIDATION_TIMEOUT_MS"] = "10000"
os.environ["ARENA_BOT_STARTUP_TIMEOUT_MS"] = "10000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import inspect  # noqa: E402

from arena.config import settings  # noqa: E402
from arena.db import Base, SessionLocal, engine  # noqa: E402
from arena.migrations import run_migrations  # noqa: E402
from arena.queue import match_queue  # noqa: E402
from main import app  # noqa: E402

WINNER_BOT = """
class Player:
    def __init__(self, player_id):
        self.player_id = player_id

    def play(self, board):
        preferred = [(1, 0), (1, 1), (1, 2)] if self.player_id == 1 else [(0, 1), (1, 1), (2, 1)]
        for row, col in preferred:
            if board.board[row][col] == 0:
                return (row, col)
        for row in range(board.size):
            for col in range(board.size):
                if board.board[row][col] == 0:
                    return (row, col)
        return (0, 0)
"""

LOSER_BOT = """
class Player:
    def __init__(self, player_id):
        pass

    def play(self, board):
        order = [(0, 0), (0, 2), (2, 0), (2, 2), (0, 1), (1, 0), (1, 2), (2, 1), (1, 1)]
        for row, col in order:
            if board.board[row][col] == 0:
                return (row, col)
        return (0, 0)
"""


@pytest.fixture(scope="session", autouse=True)
def _schema():
    settings.ensure_directories()
    run_migrations()
    yield


@pytest.fixture(autouse=True)
def _clean_state():
    yield
    match_queue.stop()
    if inspect(engine).has_table("bots"):
        with engine.begin() as connection:
            for table in reversed(Base.metadata.sorted_tables):
                connection.execute(table.delete())
    shutil.rmtree(settings.bots_dir, ignore_errors=True)


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db():
    with SessionLocal() as session:
        yield session


def upload_bot(
    client: TestClient,
    name: str,
    source: str = WINNER_BOT,
    filename: str = "bot.py",
):
    return client.post(
        "/bots",
        data={"name": name},
        files={"file": (filename, source, "text/x-python")},
    )
