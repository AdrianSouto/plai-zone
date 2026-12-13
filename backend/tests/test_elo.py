from arena.elo import apply_game_result, expected_score, rating_delta
from arena.models import Bot, BotStats


def test_equal_ratings_have_even_odds():
    assert expected_score(1500, 1500) == 0.5
    assert rating_delta(1500, 1500, k=32) == 16


def test_underdog_gains_more():
    favored = expected_score(1700, 1500)
    underdog = expected_score(1500, 1700)
    assert favored > 0.5
    assert underdog < 0.5
    assert abs(favored + underdog - 1.0) < 1e-9


def test_apply_game_result_updates_rating_and_record(db):
    winner = Bot(name="Ganador", version=1, file_path="x", status="active", is_house=False)
    winner.stats = BotStats(rating=1600.0, wins=0, losses=0, games=0)
    loser = Bot(name="Perdedor", version=1, file_path="y", status="active", is_house=False)
    loser.stats = BotStats(rating=1400.0, wins=0, losses=0, games=0)
    db.add_all([winner, loser])
    db.commit()

    delta = apply_game_result(db, winner.id, loser.id)
    db.commit()
    db.refresh(winner.stats)
    db.refresh(loser.stats)

    assert delta > 0
    assert winner.stats.rating > 1600.0
    assert loser.stats.rating < 1400.0
    assert winner.stats.wins == 1
    assert winner.stats.games == 1
    assert loser.stats.losses == 1
    assert loser.stats.games == 1
    assert (
        round(winner.stats.rating + loser.stats.rating, 1)
        == round(1600.0 + 1400.0, 1)
    )
