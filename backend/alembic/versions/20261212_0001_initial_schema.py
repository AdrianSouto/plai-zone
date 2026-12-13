"""Esquema inicial de la arena.

Revision ID: 20261212_0001
Revises:
Create Date: 2026-12-12
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261212_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "bots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("is_house", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bots_name", "bots", ["name"], unique=False)
    op.create_index("ix_bots_status", "bots", ["status"], unique=False)

    op.create_table(
        "bot_stats",
        sa.Column("bot_id", sa.Integer(), nullable=False),
        sa.Column("rating", sa.Float(), nullable=False),
        sa.Column("wins", sa.Integer(), nullable=False),
        sa.Column("losses", sa.Integer(), nullable=False),
        sa.Column("games", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["bot_id"], ["bots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("bot_id"),
    )
    op.create_index("ix_bot_stats_rating", "bot_stats", ["rating"], unique=False)

    op.create_table(
        "matches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("bot1_id", sa.Integer(), nullable=False),
        sa.Column("bot2_id", sa.Integer(), nullable=False),
        sa.Column("board_size", sa.Integer(), nullable=False),
        sa.Column("time_limit_ms", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("winner_bot_id", sa.Integer(), nullable=True),
        sa.Column("score_bot1", sa.Integer(), nullable=False),
        sa.Column("score_bot2", sa.Integer(), nullable=False),
        sa.Column("end_reason", sa.String(length=40), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["bot1_id"], ["bots.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["bot2_id"], ["bots.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["winner_bot_id"], ["bots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_matches_bot1_id", "matches", ["bot1_id"], unique=False)
    op.create_index("ix_matches_bot2_id", "matches", ["bot2_id"], unique=False)
    op.create_index("ix_matches_status", "matches", ["status"], unique=False)

    op.create_table(
        "match_games",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("game_number", sa.Integer(), nullable=False),
        sa.Column("player1_bot_id", sa.Integer(), nullable=False),
        sa.Column("player2_bot_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("winner_bot_id", sa.Integer(), nullable=True),
        sa.Column("winner_player", sa.Integer(), nullable=True),
        sa.Column("end_reason", sa.String(length=40), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("moves", sa.JSON(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["player1_bot_id"], ["bots.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["player2_bot_id"], ["bots.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["winner_bot_id"], ["bots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_match_games_match_id", "match_games", ["match_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_match_games_match_id", table_name="match_games")
    op.drop_table("match_games")

    op.drop_index("ix_matches_status", table_name="matches")
    op.drop_index("ix_matches_bot2_id", table_name="matches")
    op.drop_index("ix_matches_bot1_id", table_name="matches")
    op.drop_table("matches")

    op.drop_index("ix_bot_stats_rating", table_name="bot_stats")
    op.drop_table("bot_stats")

    op.drop_index("ix_bots_status", table_name="bots")
    op.drop_index("ix_bots_name", table_name="bots")
    op.drop_table("bots")
