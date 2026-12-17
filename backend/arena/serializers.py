"""Conversión de modelos a esquemas de respuesta."""

from .models import Bot, Match, MatchGame
from .schemas import (
    BotOut,
    BotRef,
    GameOut,
    LeaderboardEntry,
    MatchOut,
    MatchSummary,
)


def _stats_values(bot: Bot) -> tuple[float, int, int, int]:
    stats = bot.stats
    if stats is None:
        return 1500.0, 0, 0, 0
    return stats.rating, stats.wins, stats.losses, stats.games


def bot_out(bot: Bot) -> BotOut:
    rating, wins, losses, games = _stats_values(bot)
    return BotOut(
        id=bot.id,
        name=bot.name,
        version=bot.version,
        status=bot.status,
        is_house=bot.is_house,
        rating=round(rating, 1),
        wins=wins,
        losses=losses,
        games=games,
        created_at=bot.created_at,
        updated_at=bot.updated_at,
    )


def bot_ref(bot: Bot) -> BotRef:
    rating, _, _, _ = _stats_values(bot)
    return BotRef(
        id=bot.id,
        name=bot.name,
        version=bot.version,
        is_house=bot.is_house,
        rating=round(rating, 1),
    )


def game_out(game: MatchGame) -> GameOut:
    return GameOut(
        id=game.id,
        game_number=game.game_number,
        status=game.status,
        player1_bot_id=game.player1_bot_id,
        player2_bot_id=game.player2_bot_id,
        winner_bot_id=game.winner_bot_id,
        winner_player=game.winner_player,
        end_reason=game.end_reason,
        detail=game.detail,
        moves=game.moves or [],
        started_at=game.started_at,
        finished_at=game.finished_at,
    )


def match_out(match: Match) -> MatchOut:
    return MatchOut(
        id=match.id,
        status=match.status,
        board_size=match.board_size,
        time_limit_ms=match.time_limit_ms,
        bot1=bot_ref(match.bot1),
        bot2=bot_ref(match.bot2),
        winner_bot_id=match.winner_bot_id,
        score_bot1=match.score_bot1,
        score_bot2=match.score_bot2,
        end_reason=match.end_reason,
        detail=match.detail,
        created_at=match.created_at,
        started_at=match.started_at,
        finished_at=match.finished_at,
        games=[game_out(game) for game in match.games],
    )


def match_summary(match: Match) -> MatchSummary:
    return MatchSummary(
        id=match.id,
        status=match.status,
        board_size=match.board_size,
        time_limit_ms=match.time_limit_ms,
        bot1=bot_ref(match.bot1),
        bot2=bot_ref(match.bot2),
        winner_bot_id=match.winner_bot_id,
        score_bot1=match.score_bot1,
        score_bot2=match.score_bot2,
        end_reason=match.end_reason,
        created_at=match.created_at,
        started_at=match.started_at,
        finished_at=match.finished_at,
    )


def leaderboard_entry(rank: int, bot: Bot) -> LeaderboardEntry:
    rating, wins, losses, games = _stats_values(bot)
    win_rate = (wins / games) if games else 0.0
    return LeaderboardEntry(
        rank=rank,
        bot_id=bot.id,
        name=bot.name,
        rating=round(rating, 1),
        wins=wins,
        losses=losses,
        games=games,
        win_rate=round(win_rate, 4),
        is_house=bot.is_house,
    )
