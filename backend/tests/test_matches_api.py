import time

from .conftest import LOSER_BOT, WINNER_BOT, upload_bot


def _wait_for_match(client, match_id: int, timeout: float = 30.0) -> dict:
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        response = client.get(f"/matches/{match_id}")
        assert response.status_code == 200, response.text
        last = response.json()
        if last["status"] in {"finished", "failed"}:
            return last
        time.sleep(0.1)
    raise AssertionError(f"El reto no terminó a tiempo: {last}")


def test_full_match_updates_ranking(client):
    winner = upload_bot(client, "Ganador", WINNER_BOT).json()["bot"]
    loser = upload_bot(client, "Perdedor", LOSER_BOT).json()["bot"]

    created = client.post(
        "/matches",
        json={
            "bot1_id": winner["id"],
            "bot2_id": loser["id"],
            "board_size": 3,
            "time_limit_ms": 2000,
        },
    )
    assert created.status_code == 202, created.text
    match = created.json()
    assert match["status"] in {"queued", "running"}
    assert len(match["games"]) == 2
    assert match["games"][0]["player1_bot_id"] == winner["id"]
    assert match["games"][0]["player2_bot_id"] == loser["id"]
    assert match["games"][1]["player1_bot_id"] == loser["id"]
    assert match["games"][1]["player2_bot_id"] == winner["id"]

    finished = _wait_for_match(client, match["id"])
    assert finished["status"] == "finished", finished
    assert finished["winner_bot_id"] == winner["id"]
    assert finished["score_bot1"] == 2
    assert finished["score_bot2"] == 0
    assert finished["end_reason"] == "finished"
    assert len(finished["games"]) == 2
    for game in finished["games"]:
        assert game["status"] == "finished"
        assert game["end_reason"] == "connection"
        assert game["winner_player"] in {1, 2}
        assert len(game["moves"]) > 0
        assert game["moves"][0]["number"] == 1
        assert game["moves"][0]["player"] == 1
        for move in game["moves"]:
            assert 0 <= move["row"] < 3
            assert 0 <= move["col"] < 3

    leaderboard = client.get("/leaderboard")
    assert leaderboard.status_code == 200
    entries = leaderboard.json()
    assert entries[0]["bot_id"] == winner["id"]
    assert entries[0]["rank"] == 1
    assert entries[0]["rating"] > 1500
    assert entries[0]["wins"] == 2
    assert entries[0]["games"] == 2
    assert entries[1]["bot_id"] == loser["id"]
    assert entries[1]["rating"] < 1500
    assert entries[1]["losses"] == 2
    assert entries[1]["win_rate"] == 0.0

    history = client.get("/matches?limit=10")
    assert history.status_code == 200
    assert history.json()[0]["id"] == match["id"]

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"


def test_create_match_validations(client):
    first = upload_bot(client, "Uno", WINNER_BOT).json()["bot"]
    second = upload_bot(client, "Dos", LOSER_BOT).json()["bot"]

    same = client.post("/matches", json={"bot1_id": first["id"], "bot2_id": first["id"]})
    assert same.status_code == 400

    bad_board = client.post(
        "/matches",
        json={"bot1_id": first["id"], "bot2_id": second["id"], "board_size": 2},
    )
    assert bad_board.status_code == 400

    bad_time = client.post(
        "/matches",
        json={
            "bot1_id": first["id"],
            "bot2_id": second["id"],
            "time_limit_ms": 1,
        },
    )
    assert bad_time.status_code == 400

    too_slow = client.post(
        "/matches",
        json={
            "bot1_id": first["id"],
            "bot2_id": second["id"],
            "time_limit_ms": 30001,
        },
    )
    assert too_slow.status_code == 400

    missing = client.post("/matches", json={"bot1_id": first["id"], "bot2_id": 999999})
    assert missing.status_code == 404

    assert client.get("/matches/999999").status_code == 404
