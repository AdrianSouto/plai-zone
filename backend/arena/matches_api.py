"""Endpoints para crear retos y consultar partidas."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from .config import settings
from .constants import BOT_ACTIVE, MATCH_QUEUED
from .db import get_db
from .models import Bot, Match, MatchGame
from .queue import match_queue
from .schemas import MatchCreate, MatchOut, MatchSummary
from .serializers import match_out, match_summary

router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("", response_model=MatchOut, status_code=202)
def create_match(
    payload: MatchCreate,
    db: Annotated[Session, Depends(get_db)],
) -> MatchOut:
    if payload.bot1_id == payload.bot2_id:
        raise HTTPException(status_code=400, detail="Un bot no puede retarse a sí mismo.")

    board_size = payload.board_size if payload.board_size is not None else settings.default_board_size
    if not settings.min_board_size <= board_size <= settings.max_board_size:
        raise HTTPException(
            status_code=400,
            detail=(
                "El tablero debe medir entre "
                f"{settings.min_board_size} y {settings.max_board_size} casillas por lado."
            ),
        )

    time_limit_ms = (
        payload.time_limit_ms
        if payload.time_limit_ms is not None
        else settings.default_time_limit_ms
    )
    if not settings.min_time_limit_ms <= time_limit_ms <= settings.max_time_limit_ms:
        raise HTTPException(
            status_code=400,
            detail=(
                "El tiempo por jugada debe estar entre "
                f"{settings.min_time_limit_ms} y {settings.max_time_limit_ms} ms."
            ),
        )

    bots = db.scalars(
        select(Bot).where(
            Bot.id.in_((payload.bot1_id, payload.bot2_id)),
            Bot.status == BOT_ACTIVE,
        )
    ).all()
    found = {bot.id: bot for bot in bots}
    if payload.bot1_id not in found or payload.bot2_id not in found:
        raise HTTPException(status_code=404, detail="Alguno de los bots no existe o está inactivo.")

    match = Match(
        bot1_id=payload.bot1_id,
        bot2_id=payload.bot2_id,
        board_size=board_size,
        time_limit_ms=time_limit_ms,
        status=MATCH_QUEUED,
        score_bot1=0,
        score_bot2=0,
    )
    match.games = [
        MatchGame(
            game_number=1,
            player1_bot_id=payload.bot1_id,
            player2_bot_id=payload.bot2_id,
            status="pending",
            moves=[],
        ),
        MatchGame(
            game_number=2,
            player1_bot_id=payload.bot2_id,
            player2_bot_id=payload.bot1_id,
            status="pending",
            moves=[],
        ),
    ]
    db.add(match)
    db.commit()

    loaded = db.scalar(
        select(Match)
        .options(
            selectinload(Match.games),
            joinedload(Match.bot1).joinedload(Bot.stats),
            joinedload(Match.bot2).joinedload(Bot.stats),
        )
        .where(Match.id == match.id)
    )
    if loaded is None:
        raise HTTPException(status_code=500, detail="No se pudo recuperar el reto creado.")

    match_queue.enqueue(loaded.id)
    return match_out(loaded)


@router.get("", response_model=list[MatchSummary])
def list_matches(
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    status: Annotated[
        Literal["queued", "running", "finished", "failed"] | None, Query()
    ] = None,
) -> list[MatchSummary]:
    statement = (
        select(Match)
        .options(
            joinedload(Match.bot1).joinedload(Bot.stats),
            joinedload(Match.bot2).joinedload(Bot.stats),
        )
        .order_by(Match.id.desc())
        .limit(limit)
    )
    if status is not None:
        statement = statement.where(Match.status == status)
    matches = db.scalars(statement).all()
    return [match_summary(match) for match in matches]


@router.get("/{match_id}", response_model=MatchOut)
def get_match(
    match_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> MatchOut:
    match = db.scalar(
        select(Match)
        .options(
            selectinload(Match.games),
            joinedload(Match.bot1).joinedload(Bot.stats),
            joinedload(Match.bot2).joinedload(Bot.stats),
        )
        .where(Match.id == match_id)
    )
    if match is None:
        raise HTTPException(status_code=404, detail="Reto no encontrado.")
    return match_out(match)
