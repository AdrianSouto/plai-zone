"""Punto de entrada de la API de Hex Arena."""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

import play.play
from arena.bots_api import router as bots_router
from arena.config import settings
from arena.constants import MATCH_QUEUED
from arena.db import SessionLocal, get_db
from arena.leaderboard_api import router as leaderboard_router
from arena.matches_api import router as matches_router
from arena.migrations import run_migrations
from arena.models import Match
from arena.queue import match_queue
from arena.schemas import HealthOut
from arena.seed import ensure_house_bot, recover_matches

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_directories()
    run_migrations()

    with SessionLocal() as db:
        ensure_house_bot(db)
        queued_match_ids = recover_matches(db)

    match_queue.start(queued_match_ids)
    if queued_match_ids:
        logger.info("Retos recuperados en cola: %s", queued_match_ids)
    try:
        yield
    finally:
        match_queue.stop()


app = FastAPI(
    title="Hex Arena",
    description=(
        "Sube bots de Hex, enfrémtalos en retos de dos partidas y consulta el ranking Elo."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(play.play.router)
app.include_router(bots_router)
app.include_router(matches_router)
app.include_router(leaderboard_router)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"name": "Hex Arena", "docs": "/docs"}


@app.get("/health", response_model=HealthOut, tags=["health"])
def health(db: Session = Depends(get_db)) -> HealthOut:
    queued = db.scalar(
        select(func.count()).select_from(Match).where(Match.status == MATCH_QUEUED)
    )
    return HealthOut(status="ok", queued_matches=int(queued or 0))
