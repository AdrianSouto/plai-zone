"""Ranking Elo de los bots."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .config import settings
from .constants import BOT_ACTIVE
from .db import get_db
from .models import Bot
from .schemas import LeaderboardEntry
from .serializers import leaderboard_entry

router = APIRouter(tags=["leaderboard"])


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
def get_leaderboard(
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[LeaderboardEntry]:
    bots = db.scalars(
        select(Bot)
        .options(selectinload(Bot.stats))
        .where(Bot.status == BOT_ACTIVE)
    ).all()

    def sort_key(bot: Bot) -> tuple[float, int, int, str]:
        stats = bot.stats
        rating = stats.rating if stats is not None else settings.elo_initial
        wins = stats.wins if stats is not None else 0
        games = stats.games if stats is not None else 0
        return (-rating, -wins, games, bot.name.lower())

    ordered = sorted(bots, key=sort_key)[:limit]
    return [
        leaderboard_entry(rank=index + 1, bot=bot)
        for index, bot in enumerate(ordered)
    ]
