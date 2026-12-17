"""Modelos de datos de la arena."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .constants import BOT_ACTIVE, MATCH_QUEUED
from .db import Base
from .utils import utcnow


class Bot(Base):
    __tablename__ = "bots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=BOT_ACTIVE, index=True
    )
    is_house: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    stats: Mapped["BotStats | None"] = relationship(
        back_populates="bot", cascade="all, delete-orphan", uselist=False
    )


class BotStats(Base):
    __tablename__ = "bot_stats"

    bot_id: Mapped[int] = mapped_column(
        ForeignKey("bots.id", ondelete="CASCADE"), primary_key=True
    )
    rating: Mapped[float] = mapped_column(Float, nullable=False, default=1500.0, index=True)
    wins: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    losses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    games: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    bot: Mapped[Bot] = relationship(back_populates="stats")


class Match(Base):
    """Un reto: dos bots enfrentados en dos partidas con colores cambiados."""

    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot1_id: Mapped[int] = mapped_column(
        ForeignKey("bots.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    bot2_id: Mapped[int] = mapped_column(
        ForeignKey("bots.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    board_size: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    time_limit_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=30_000)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=MATCH_QUEUED, index=True
    )
    winner_bot_id: Mapped[int | None] = mapped_column(
        ForeignKey("bots.id", ondelete="SET NULL"), nullable=True
    )
    score_bot1: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    score_bot2: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    end_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    bot1: Mapped[Bot] = relationship(foreign_keys=[bot1_id])
    bot2: Mapped[Bot] = relationship(foreign_keys=[bot2_id])
    winner_bot: Mapped[Bot | None] = relationship(foreign_keys=[winner_bot_id])
    games: Mapped[list["MatchGame"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
        order_by="MatchGame.game_number",
    )


class MatchGame(Base):
    """Una partida de un reto. El jugador 1 juega izquierda-derecha."""

    __tablename__ = "match_games"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    game_number: Mapped[int] = mapped_column(Integer, nullable=False)
    player1_bot_id: Mapped[int] = mapped_column(
        ForeignKey("bots.id", ondelete="RESTRICT"), nullable=False
    )
    player2_bot_id: Mapped[int] = mapped_column(
        ForeignKey("bots.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    winner_bot_id: Mapped[int | None] = mapped_column(
        ForeignKey("bots.id", ondelete="SET NULL"), nullable=True
    )
    winner_player: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    moves: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    match: Mapped[Match] = relationship(back_populates="games")
    player1_bot: Mapped[Bot] = relationship(foreign_keys=[player1_bot_id])
    player2_bot: Mapped[Bot] = relationship(foreign_keys=[player2_bot_id])
    winner_bot: Mapped[Bot | None] = relationship(foreign_keys=[winner_bot_id])
