import random

import pytest

from play.types.HexBoard import DisjointSet, HexBoard


def test_clone_is_independent_and_keeps_size():
    original = HexBoard([[1, 0, 0], [0, 2, 0], [0, 0, 0]])
    clone = original.clone()

    assert clone.size == 3
    assert clone.board == original.board
    assert clone.board is not original.board

    clone.board[0][0] = 2
    clone.place_piece(2, 2, 1)
    assert original.board[0][0] == 1
    assert original.board[2][2] == 0


def test_player_one_connects_left_to_right():
    board = HexBoard([[1, 1, 1], [2, 2, 0], [0, 0, 0]])
    assert board.check_connection(1) is True
    assert board.check_connection(2) is False


def test_player_two_connects_top_to_bottom():
    board = HexBoard([[1, 2, 0], [1, 2, 0], [0, 2, 0]])
    assert board.check_connection(2) is True
    assert board.check_connection(1) is False


def test_connection_returns_false_explicitly():
    board = HexBoard([[0, 0, 0], [0, 0, 0], [0, 0, 0]])
    assert board.check_connection(1) is False
    assert board.check_connection(2) is False


def _play_random_game(size: int, seed: int) -> int | None:
    rng = random.Random(seed)
    board = HexBoard([[0 for _ in range(size)] for _ in range(size)])
    connections = DisjointSet(size)
    cells = [(row, col) for row in range(size) for col in range(size)]
    rng.shuffle(cells)

    player = 1
    for row, col in cells:
        assert board.place_piece(row, col, player)
        connections.merge_neighbors(board.board, row, col)

        expected = board.check_connection(player)
        actual = connections.has_connection(row, col, player)
        assert actual is expected, (
            f"size={size} seed={seed} player={player} move=({row}, {col})"
        )
        assert board.check_connection(3 - player) is False

        if actual:
            return player
        player = 3 - player

    return None


@pytest.mark.parametrize("size", [3, 4, 5, 6, 7, 8])
def test_disjoint_set_matches_check_connection_in_random_games(size):
    winners = set()
    for seed in range(40):
        winner = _play_random_game(size, seed)
        # En Hex no hay empates: un tablero lleno siempre tiene conexión.
        assert winner in {1, 2}
        winners.add(winner)

    assert winners == {1, 2}
