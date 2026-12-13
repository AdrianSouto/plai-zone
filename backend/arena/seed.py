"""Tareas de arranque: bot de la casa y recuperación de retos."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .config import BASE_DIR, settings
from .constants import (
    BOT_ACTIVE,
    GAME_FAILED,
    GAME_PENDING,
    GAME_RUNNING,
    MATCH_FAILED,
    MATCH_QUEUED,
    MATCH_RUNNING,
    REASON_INTERRUPTED,
)
from .models import Bot, BotStats, Match
from .utils import utcnow


def ensure_house_bot(db: Session) -> Bot | None:
    """Da de alta a PlayerAdrIAn una sola vez, como bot de la casa."""
    if not settings.seed_house_bot:
        return None

    existing = db.scalar(select(Bot).where(Bot.is_house.is_(True)))
    if existing is not None:
        return existing

    wrapper = BASE_DIR / "house_bots" / "player_adrian.py"
    if not wrapper.is_file():
        return None

    bot = Bot(
        name="PlayerAdrIAn",
        version=1,
        file_path=str(wrapper),
        token_hash=None,
        status=BOT_ACTIVE,
        is_house=True,
    )
    bot.stats = BotStats(
        rating=settings.elo_initial,
        wins=0,
        losses=0,
        games=0,
    )
    db.add(bot)
    db.commit()
    db.refresh(bot)
    return bot


def recover_matches(db: Session) -> list[int]:
    """Devuelve los retos en cola y marca como interrumpidos los que estaban corriendo."""
    match_ids: list[int] = []
    matches = db.scalars(
        select(Match)
        .options(selectinload(Match.games))
        .where(Match.status.in_((MATCH_QUEUED, MATCH_RUNNING)))
    ).all()

    for match in matches:
        if match.status == MATCH_QUEUED:
            match_ids.append(match.id)
            continue

        match.status = MATCH_FAILED
        match.end_reason = REASON_INTERRUPTED
        match.detail = "El servidor se reinició mientras se jugaba este reto."
        match.finished_at = utcnow()
        for game in match.games:
            if game.status in (GAME_PENDING, GAME_RUNNING):
                game.status = GAME_FAILED
                game.end_reason = REASON_INTERRUPTED
                game.detail = "La partida se interrumpió por un reinicio del servidor."
                game.finished_at = utcnow()

    db.commit()
    return match_ids
