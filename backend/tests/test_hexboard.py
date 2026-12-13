from play.types.HexBoard import HexBoard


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
