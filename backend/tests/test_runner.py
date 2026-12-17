from arena.models import Bot, BotStats, Match, MatchGame
from arena.runner import run_match


def test_queued_match_is_aborted_if_a_bot_is_deleted(db):
    first = Bot(name="Uno", version=1, file_path="x", status="active", is_house=False)
    first.stats = BotStats(rating=1500.0, wins=0, losses=0, games=0)
    second = Bot(name="Dos", version=1, file_path="y", status="active", is_house=False)
    second.stats = BotStats(rating=1500.0, wins=0, losses=0, games=0)
    db.add_all([first, second])
    db.commit()

    match = Match(
        bot1_id=first.id,
        bot2_id=second.id,
        board_size=3,
        time_limit_ms=1000,
        status="queued",
        score_bot1=0,
        score_bot2=0,
    )
    match.games = [
        MatchGame(
            game_number=1,
            player1_bot_id=first.id,
            player2_bot_id=second.id,
            status="pending",
            moves=[],
        ),
        MatchGame(
            game_number=2,
            player1_bot_id=second.id,
            player2_bot_id=first.id,
            status="pending",
            moves=[],
        ),
    ]
    db.add(match)
    db.commit()

    second.status = "deleted"
    db.commit()

    run_match(match.id)

    db.expire_all()
    refreshed = db.get(Match, match.id)
    assert refreshed is not None
    assert refreshed.status == "failed"
    assert refreshed.end_reason == "failed"
    assert all(game.status == "failed" for game in refreshed.games)
    assert db.get(BotStats, first.id).games == 0
    assert db.get(BotStats, second.id).games == 0


def test_runner_ignores_matches_that_are_not_queued(db):
    first = Bot(name="Tres", version=1, file_path="x", status="active", is_house=False)
    second = Bot(name="Cuatro", version=1, file_path="y", status="active", is_house=False)
    db.add_all([first, second])
    db.commit()

    match = Match(
        bot1_id=first.id,
        bot2_id=second.id,
        board_size=3,
        time_limit_ms=1000,
        status="finished",
        score_bot1=2,
        score_bot2=0,
    )
    db.add(match)
    db.commit()

    run_match(match.id)

    db.expire_all()
    refreshed = db.get(Match, match.id)
    assert refreshed.status == "finished"
    assert refreshed.score_bot1 == 2
