"""Ejecución de un reto completo y persistencia de resultados."""

from __future__ import annotations

import logging
import threading
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .constants import (
    BOT_ACTIVE,
    GAME_FAILED,
    GAME_FINISHED,
    GAME_PENDING,
    GAME_RUNNING,
    MATCH_FAILED,
    MATCH_FINISHED,
    MATCH_QUEUED,
    MATCH_RUNNING,
    REASON_BOARD_FULL,
    REASON_CANCELLED,
    REASON_CONNECTION,
    REASON_CRASH,
    REASON_DRAW,
    REASON_EXCEPTION,
    REASON_FAILED,
    REASON_FINISHED,
    REASON_INTERRUPTED,
    REASON_INVALID_MOVE,
    REASON_STARTUP,
    REASON_TAMPERED,
    REASON_TIMEOUT,
)
from .db import SessionLocal
from .elo import apply_game_result
from .models import Bot, Match, MatchGame
from .referee import GameResult, MoveRecord, play_game
from .utils import utcnow

logger = logging.getLogger(__name__)


def _short_error(raw: str | None, limit: int = 600) -> str | None:
    if not raw:
        return None
    lines = [line.strip() for line in raw.strip().splitlines() if line.strip()]
    text = lines[-1] if lines else raw.strip()
    return text[:limit]


def _bot_name(db: Session, bot_id: int) -> str:
    bot = db.get(Bot, bot_id)
    return bot.name if bot is not None else f"Bot {bot_id}"


def _move_payload(record: MoveRecord, game: MatchGame) -> dict[str, Any]:
    bot_id = game.player1_bot_id if record.player == 1 else game.player2_bot_id
    return {
        "number": record.number,
        "player": record.player,
        "bot_id": bot_id,
        "row": record.row,
        "col": record.col,
        "elapsed_ms": record.elapsed_ms,
    }


def _game_detail(
    result: GameResult,
    time_limit_ms: int,
    winner_name: str | None,
    loser_name: str | None,
) -> str:
    next_move = len(result.moves) + 1
    error = _short_error(result.detail)
    winner_label = winner_name or "El bot"
    loser_label = loser_name or "El bot"

    if result.end_reason == REASON_CONNECTION:
        return f"{winner_label} conectó sus lados en la jugada {len(result.moves)}."
    if result.end_reason == REASON_TIMEOUT:
        return (
            f"{loser_label} agotó el límite de {time_limit_ms} ms "
            f"en la jugada {next_move}."
        )
    if result.end_reason == REASON_INVALID_MOVE:
        return f"{loser_label} devolvió una jugada inválida en la jugada {next_move}: {error or 'sin detalle'}"
    if result.end_reason == REASON_EXCEPTION:
        return f"{loser_label} lanzó una excepción en la jugada {next_move}: {error or 'sin detalle'}"
    if result.end_reason == REASON_TAMPERED:
        return f"{loser_label} modificó el tablero que recibió: {error or 'sin detalle'}"
    if result.end_reason == REASON_CRASH:
        return f"{loser_label} terminó su proceso sin devolver una jugada: {error or 'sin detalle'}"
    if result.end_reason == REASON_STARTUP:
        if winner_name is None and loser_name is None:
            return f"Ninguno de los dos bots pudo iniciarse: {error or 'sin detalle'}"
        return f"{loser_label} no pudo iniciarse: {error or 'sin detalle'}"
    if result.end_reason == REASON_BOARD_FULL:
        return "El tablero se llenó sin una conexión ganadora."
    if result.end_reason == REASON_CANCELLED:
        return "La partida se interrumpió porque el servidor se detuvo."
    return result.detail or "La partida terminó sin un resultado."


def _abort_match(
    db: Session,
    match: Match,
    reason: str,
    detail: str,
) -> None:
    match.status = MATCH_FAILED
    match.end_reason = reason
    match.detail = detail
    match.finished_at = utcnow()
    for game in match.games:
        if game.status in (GAME_PENDING, GAME_RUNNING):
            game.status = GAME_FAILED
            game.end_reason = reason
            game.detail = detail
            game.finished_at = utcnow()
    db.commit()


def run_match(match_id: int, cancel_event: threading.Event | None = None) -> None:
    """Ejecuta las dos partidas de un reto, en orden y con colores cambiados."""
    with SessionLocal() as db:
        match = db.scalar(
            select(Match)
            .options(selectinload(Match.games))
            .where(Match.id == match_id)
        )
        if match is None or match.status != MATCH_QUEUED:
            return
        if cancel_event is not None and cancel_event.is_set():
            return

        bots = {
            bot.id: bot
            for bot in db.scalars(
                select(Bot).where(Bot.id.in_((match.bot1_id, match.bot2_id)))
            ).all()
        }
        inactive = [
            bot_id
            for bot_id in (match.bot1_id, match.bot2_id)
            if bot_id not in bots or bots[bot_id].status != BOT_ACTIVE
        ]
        if inactive:
            _abort_match(
                db,
                match,
                REASON_FAILED,
                "Uno de los bots del reto fue eliminado antes de que empezara.",
            )
            return

        match.status = MATCH_RUNNING
        match.started_at = utcnow()
        db.commit()

        bot_paths = {bot.id: bot.file_path for bot in bots.values()}

        for game in sorted(match.games, key=lambda item: item.game_number):
            if cancel_event is not None and cancel_event.is_set():
                _abort_match(
                    db,
                    match,
                    REASON_INTERRUPTED,
                    "El servidor se detuvo antes de terminar el reto.",
                )
                return

            if game.status != GAME_PENDING:
                continue

            game.status = GAME_RUNNING
            game.started_at = utcnow()
            game.end_reason = None
            game.detail = None
            game.moves = []
            db.commit()

            player_files = {
                1: bot_paths.get(game.player1_bot_id, ""),
                2: bot_paths.get(game.player2_bot_id, ""),
            }

            def on_move(record: MoveRecord, current_game: MatchGame = game) -> None:
                moves = list(current_game.moves or [])
                moves.append(_move_payload(record, current_game))
                current_game.moves = moves
                db.commit()

            result = play_game(
                player_files=player_files,
                board_size=match.board_size,
                time_limit_ms=match.time_limit_ms,
                cancel_event=cancel_event,
                on_move=on_move,
            )

            game.moves = [_move_payload(record, game) for record in result.moves]

            if result.winner_player is None:
                detail = _game_detail(
                    result,
                    match.time_limit_ms,
                    winner_name=None,
                    loser_name=None,
                )
                game.status = GAME_FAILED
                game.end_reason = result.end_reason
                game.detail = detail
                game.finished_at = utcnow()
                db.commit()

                if result.end_reason == REASON_CANCELLED:
                    _abort_match(db, match, REASON_INTERRUPTED, detail)
                else:
                    _abort_match(db, match, result.end_reason, detail)
                return

            winner_bot_id = (
                game.player1_bot_id
                if result.winner_player == 1
                else game.player2_bot_id
            )
            loser_bot_id = (
                game.player2_bot_id
                if result.winner_player == 1
                else game.player1_bot_id
            )
            winner_name = _bot_name(db, winner_bot_id)
            loser_name = _bot_name(db, loser_bot_id)

            game.status = GAME_FINISHED
            game.winner_bot_id = winner_bot_id
            game.winner_player = result.winner_player
            game.end_reason = result.end_reason
            game.detail = _game_detail(
                result,
                match.time_limit_ms,
                winner_name=winner_name,
                loser_name=loser_name,
            )
            game.finished_at = utcnow()

            apply_game_result(db, winner_bot_id, loser_bot_id)
            if winner_bot_id == match.bot1_id:
                match.score_bot1 += 1
            else:
                match.score_bot2 += 1
            db.commit()

        match.status = MATCH_FINISHED
        match.finished_at = utcnow()
        if match.score_bot1 > match.score_bot2:
            match.winner_bot_id = match.bot1_id
            match.end_reason = REASON_FINISHED
            match.detail = f"{match.bot1.name} ganó el reto {match.score_bot1}-{match.score_bot2}."
        elif match.score_bot2 > match.score_bot1:
            match.winner_bot_id = match.bot2_id
            match.end_reason = REASON_FINISHED
            match.detail = f"{match.bot2.name} ganó el reto {match.score_bot2}-{match.score_bot1}."
        else:
            match.winner_bot_id = None
            match.end_reason = REASON_DRAW
            match.detail = (
                f"El reto terminó empatado {match.score_bot1}-{match.score_bot2}."
            )
        db.commit()


def mark_match_failed(match_id: int, detail: str) -> None:
    """Marca un reto como fallido por un error interno."""
    with SessionLocal() as db:
        match = db.scalar(
            select(Match)
            .options(selectinload(Match.games))
            .where(Match.id == match_id)
        )
        if match is None or match.status in (MATCH_FINISHED, MATCH_FAILED):
            return
        _abort_match(db, match, REASON_FAILED, detail[:2000])
