"""Endpoints para subir, listar y gestionar bots."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from starlette.concurrency import run_in_threadpool

from .config import settings
from .constants import BOT_ACTIVE, BOT_DELETED
from .db import get_db
from .models import Bot, BotStats
from .schemas import BotCreated, BotOut
from .security import generate_token, hash_token, token_matches
from .serializers import bot_out
from .utils import utcnow
from .validation import static_validate, validate_bot_file

router = APIRouter(prefix="/bots", tags=["bots"])


def _clean_name(name: str) -> str:
    clean = name.strip()
    if not clean:
        raise HTTPException(status_code=400, detail="El nombre del bot no puede estar vacío.")
    if len(clean) > 60:
        raise HTTPException(status_code=400, detail="El nombre del bot no puede superar 60 caracteres.")
    if any(ord(char) < 32 for char in clean):
        raise HTTPException(status_code=400, detail="El nombre del bot contiene caracteres inválidos.")
    return clean


def _get_active_bot(db: Session, bot_id: int) -> Bot:
    bot = db.scalar(
        select(Bot)
        .options(selectinload(Bot.stats))
        .where(Bot.id == bot_id, Bot.status == BOT_ACTIVE)
    )
    if bot is None:
        raise HTTPException(status_code=404, detail="Bot no encontrado.")
    return bot


def _check_management_token(bot: Bot, token: str | None) -> None:
    if bot.is_house:
        raise HTTPException(status_code=403, detail="El bot de la casa no se puede modificar.")
    if not token:
        raise HTTPException(
            status_code=401,
            detail="Falta el token de gestión del bot (cabecera X-Bot-Token).",
        )
    if not token_matches(token, bot.token_hash):
        raise HTTPException(status_code=403, detail="Token de gestión inválido.")


async def _read_upload(file: UploadFile) -> bytes:
    if not file.filename or not file.filename.lower().endswith(".py"):
        raise HTTPException(status_code=400, detail="El bot debe ser un archivo .py.")

    contents = await file.read(settings.max_bot_file_bytes + 1)
    if len(contents) > settings.max_bot_file_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"El archivo supera el límite de {settings.max_bot_file_bytes} bytes.",
        )
    if not contents.strip():
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    try:
        source = contents.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="El archivo debe estar codificado en UTF-8.")

    error = static_validate(source)
    if error is not None:
        raise HTTPException(status_code=400, detail=error)
    return contents


def _write_temp(contents: bytes) -> Path:
    settings.ensure_directories()
    temp_path = settings.bots_dir / f".upload-{uuid.uuid4().hex}.py"
    temp_path.write_bytes(contents)
    return temp_path


async def _validate_or_raise(temp_path: Path) -> None:
    error = await run_in_threadpool(validate_bot_file, temp_path)
    if error is not None:
        raise HTTPException(status_code=400, detail=f"El bot no pasó la validación: {error}")


def _new_bot_path() -> Path:
    return settings.bots_dir / f"bot-{uuid.uuid4().hex}.py"


def _safe_unlink(path_value: str | None) -> None:
    if not path_value:
        return
    try:
        path = Path(path_value).resolve()
        bots_dir = settings.bots_dir.resolve()
        if path.is_relative_to(bots_dir):
            path.unlink(missing_ok=True)
    except OSError:
        pass


@router.post("", response_model=BotCreated, status_code=201)
async def create_bot(
    name: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
    db: Annotated[Session, Depends(get_db)],
) -> BotCreated:
    clean_name = _clean_name(name)
    contents = await _read_upload(file)
    temp_path = _write_temp(contents)
    final_path = _new_bot_path()

    try:
        await _validate_or_raise(temp_path)
        os.replace(temp_path, final_path)

        token = generate_token()
        bot = Bot(
            name=clean_name,
            version=1,
            file_path=str(final_path),
            token_hash=hash_token(token),
            status=BOT_ACTIVE,
            is_house=False,
        )
        bot.stats = BotStats(
            rating=settings.elo_initial,
            wins=0,
            losses=0,
            games=0,
        )
        db.add(bot)
        try:
            db.commit()
        except BaseException:
            db.rollback()
            final_path.unlink(missing_ok=True)
            raise
    finally:
        temp_path.unlink(missing_ok=True)

    return BotCreated(bot=bot_out(bot), token=token)


@router.get("", response_model=list[BotOut])
def list_bots(db: Annotated[Session, Depends(get_db)]) -> list[BotOut]:
    bots = db.scalars(
        select(Bot)
        .options(selectinload(Bot.stats))
        .where(Bot.status == BOT_ACTIVE)
        .order_by(Bot.is_house.desc(), Bot.name.asc(), Bot.id.asc())
    ).all()
    return [bot_out(bot) for bot in bots]


@router.get("/{bot_id}", response_model=BotOut)
def get_bot(bot_id: int, db: Annotated[Session, Depends(get_db)]) -> BotOut:
    return bot_out(_get_active_bot(db, bot_id))


@router.put("/{bot_id}", response_model=BotOut)
async def update_bot(
    bot_id: int,
    file: Annotated[UploadFile, File()],
    db: Annotated[Session, Depends(get_db)],
    x_bot_token: str | None = Header(default=None, alias="X-Bot-Token"),
) -> BotOut:
    bot = _get_active_bot(db, bot_id)
    _check_management_token(bot, x_bot_token)

    contents = await _read_upload(file)
    temp_path = _write_temp(contents)
    new_path = _new_bot_path()
    old_path = bot.file_path

    try:
        await _validate_or_raise(temp_path)
        os.replace(temp_path, new_path)

        bot.file_path = str(new_path)
        bot.version += 1
        bot.updated_at = utcnow()
        try:
            db.commit()
        except BaseException:
            db.rollback()
            new_path.unlink(missing_ok=True)
            raise

        _safe_unlink(old_path)
    finally:
        temp_path.unlink(missing_ok=True)

    return bot_out(bot)


@router.delete("/{bot_id}", status_code=204)
def delete_bot(
    bot_id: int,
    db: Annotated[Session, Depends(get_db)],
    x_bot_token: str | None = Header(default=None, alias="X-Bot-Token"),
) -> Response:
    bot = _get_active_bot(db, bot_id)
    _check_management_token(bot, x_bot_token)

    old_path = bot.file_path
    bot.status = BOT_DELETED
    bot.token_hash = None
    bot.updated_at = utcnow()
    db.commit()
    _safe_unlink(old_path)
    return Response(status_code=204)
