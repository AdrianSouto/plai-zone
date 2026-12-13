import tempfile
from pathlib import Path

import pytest

from arena.config import BASE_DIR
from arena.referee import play_game

from .conftest import LOSER_BOT, WINNER_BOT

VALIDATION_BOT = """
class Player:
    def __init__(self, player_id):
        pass

    def play(self, board):
        return (0, 0)
"""

SLOW_BOT = """
import time

class Player:
    def __init__(self, player_id):
        pass

    def play(self, board):
        time.sleep(5)
        return (0, 0)
"""

CRASH_BOT = """
import os

class Player:
    def __init__(self, player_id):
        pass

    def play(self, board):
        os._exit(1)
"""

TAMPER_BOT = """
class Player:
    def __init__(self, player_id):
        pass

    def play(self, board):
        board.board[0][0] = 2
        return (1, 1)
"""


@pytest.fixture()
def bot_files():
    root = Path(tempfile.mkdtemp(prefix="hexarena-referee-"))
    files = {
        "winner": root / "winner.py",
        "loser": root / "loser.py",
        "slow": root / "slow.py",
        "crash": root / "crash.py",
        "tamper": root / "tamper.py",
        "validation": root / "validation.py",
    }
    files["winner"].write_text(WINNER_BOT, encoding="utf-8")
    files["loser"].write_text(LOSER_BOT, encoding="utf-8")
    files["slow"].write_text(SLOW_BOT, encoding="utf-8")
    files["crash"].write_text(CRASH_BOT, encoding="utf-8")
    files["tamper"].write_text(TAMPER_BOT, encoding="utf-8")
    files["validation"].write_text(VALIDATION_BOT, encoding="utf-8")
    return {name: str(path) for name, path in files.items()}


def test_referee_detects_connection_and_records_moves(bot_files):
    result = play_game(
        {1: bot_files["winner"], 2: bot_files["loser"]}, board_size=3, time_limit_ms=2000
    )
    assert result.end_reason == "connection"
    assert result.winner_player == 1
    assert result.loser_player == 2
    assert len(result.moves) == 5
    assert [move.player for move in result.moves] == [1, 2, 1, 2, 1]
    assert all(move.elapsed_ms >= 0 for move in result.moves)


def test_referee_swaps_colors(bot_files):
    result = play_game(
        {1: bot_files["loser"], 2: bot_files["winner"]}, board_size=3, time_limit_ms=2000
    )
    assert result.winner_player == 2
    assert result.loser_player == 1


def test_referee_flags_timeout(bot_files):
    result = play_game(
        {1: bot_files["slow"], 2: bot_files["winner"]}, board_size=3, time_limit_ms=250
    )
    assert result.end_reason == "timeout"
    assert result.winner_player == 2
    assert result.loser_player == 1


def test_referee_flags_occupied_move(bot_files):
    result = play_game(
        {1: bot_files["validation"], 2: bot_files["winner"]}, board_size=3, time_limit_ms=1000
    )
    assert result.end_reason == "invalid_move"
    assert result.winner_player == 2
    assert result.loser_player == 1
    assert "ocupada" in (result.detail or "")


def test_referee_flags_tampered_board(bot_files):
    result = play_game(
        {1: bot_files["tamper"], 2: bot_files["winner"]}, board_size=3, time_limit_ms=1000
    )
    assert result.end_reason == "tampered"
    assert result.winner_player == 2
    assert result.loser_player == 1


def test_referee_flags_crashed_process(bot_files):
    result = play_game(
        {1: bot_files["crash"], 2: bot_files["winner"]}, board_size=3, time_limit_ms=1000
    )
    assert result.end_reason == "crash"
    assert result.winner_player == 2
    assert result.loser_player == 1


def test_referee_flags_startup_failure(bot_files):
    result = play_game(
        {1: bot_files["winner"], 2: str(Path(bot_files["winner"]).parent / "missing.py")},
        board_size=3,
        time_limit_ms=1000,
    )
    assert result.end_reason == "startup_failure"
    assert result.winner_player == 1
    assert result.loser_player == 2


def test_house_bot_wrapper_loads_in_its_own_process(bot_files):
    wrapper = BASE_DIR / "house_bots" / "player_adrian.py"
    assert wrapper.is_file()

    result = play_game(
        {1: str(wrapper), 2: bot_files["winner"]},
        board_size=3,
        time_limit_ms=5000,
    )
    assert result.end_reason == "connection"
    assert result.winner_player in {1, 2}
    assert len(result.moves) > 0
