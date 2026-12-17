"""Esquemas de entrada y salida de la API."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, PlainSerializer

from .utils import iso_utc

UTCDateTime = Annotated[
    datetime, PlainSerializer(iso_utc, return_type=str, when_used="json")
]


class BotOut(BaseModel):
    id: int
    name: str
    version: int
    status: str
    is_house: bool
    rating: float
    wins: int
    losses: int
    games: int
    created_at: UTCDateTime
    updated_at: UTCDateTime


class BotCreated(BaseModel):
    bot: BotOut
    token: str = Field(description="Token secreto. No se vuelve a mostrar.")


class BotRef(BaseModel):
    id: int
    name: str
    version: int
    is_house: bool
    rating: float


class LeaderboardEntry(BaseModel):
    rank: int
    bot_id: int
    name: str
    rating: float
    wins: int
    losses: int
    games: int
    win_rate: float
    is_house: bool


class MoveOut(BaseModel):
    number: int
    player: int
    bot_id: int
    row: int
    col: int
    elapsed_ms: int


class GameOut(BaseModel):
    id: int
    game_number: int
    status: str
    player1_bot_id: int
    player2_bot_id: int
    winner_bot_id: int | None
    winner_player: int | None
    end_reason: str | None
    detail: str | None
    moves: list[MoveOut]
    started_at: UTCDateTime | None
    finished_at: UTCDateTime | None


class MatchOut(BaseModel):
    id: int
    status: str
    board_size: int
    time_limit_ms: int
    bot1: BotRef
    bot2: BotRef
    winner_bot_id: int | None
    score_bot1: int
    score_bot2: int
    end_reason: str | None
    detail: str | None
    created_at: UTCDateTime
    started_at: UTCDateTime | None
    finished_at: UTCDateTime | None
    games: list[GameOut]


class MatchSummary(BaseModel):
    id: int
    status: str
    board_size: int
    time_limit_ms: int
    bot1: BotRef
    bot2: BotRef
    winner_bot_id: int | None
    score_bot1: int
    score_bot2: int
    end_reason: str | None
    created_at: UTCDateTime
    started_at: UTCDateTime | None
    finished_at: UTCDateTime | None


class MatchCreate(BaseModel):
    bot1_id: int
    bot2_id: int
    board_size: int | None = None
    time_limit_ms: int | None = None


class HealthOut(BaseModel):
    status: str
    queued_matches: int
