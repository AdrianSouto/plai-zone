"""Cálculo y persistencia del Elo."""

from sqlalchemy.orm import Session

from .config import settings
from .models import BotStats
from .utils import utcnow


def expected_score(rating_a: float, rating_b: float) -> float:
    """Probabilidad de que A gane contra B."""
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400.0))


def rating_delta(rating_winner: float, rating_loser: float, k: float | None = None) -> float:
    k = settings.elo_k if k is None else k
    return k * (1.0 - expected_score(rating_winner, rating_loser))


def get_or_create_stats(db: Session, bot_id: int) -> BotStats:
    stats = db.get(BotStats, bot_id)
    if stats is None:
        stats = BotStats(
            bot_id=bot_id,
            rating=settings.elo_initial,
            wins=0,
            losses=0,
            games=0,
        )
        db.add(stats)
        db.flush()
    return stats


def apply_game_result(db: Session, winner_bot_id: int, loser_bot_id: int) -> float:
    """Actualiza el Elo y el historial tras una partida. Devuelve el delta del ganador."""
    winner = get_or_create_stats(db, winner_bot_id)
    loser = get_or_create_stats(db, loser_bot_id)

    delta = rating_delta(winner.rating, loser.rating)
    winner.rating = round(winner.rating + delta, 2)
    loser.rating = round(loser.rating - delta, 2)
    winner.wins += 1
    winner.games += 1
    loser.losses += 1
    loser.games += 1
    now = utcnow()
    winner.updated_at = now
    loser.updated_at = now

    db.flush()
    return delta
