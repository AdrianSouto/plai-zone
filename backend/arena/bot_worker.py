"""Procesos hijos que cargan y ejecutan un bot.

Este módulo se importa en el proceso hijo (spawn). No debe importar la app
de FastAPI ni abrir conexiones a la base de datos.
"""

from __future__ import annotations

import copy
import importlib.util
import sys
import traceback
import uuid
from pathlib import Path
from types import ModuleType
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from play.types.HexBoard import HexBoard  # noqa: E402


def _format_exception(exc: BaseException) -> str:
    detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
    return detail[:2000] or type(exc).__name__


def _format_traceback(exc: BaseException) -> str:
    detail = traceback.format_exc(limit=6)
    return detail[-4000:] if detail else _format_exception(exc)


def _safe_send(conn: Any, payload: dict[str, Any]) -> bool:
    try:
        conn.send(payload)
        return True
    except BaseException:
        return False


def load_bot_module(file_path: str) -> ModuleType:
    """Carga un archivo .py como módulo con un nombre único."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"No existe el archivo del bot: {path}")

    module_name = f"arena_uploaded_bot_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se pudo cargar el módulo desde {path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(module_name, None)
        raise
    return module


def _instantiate_player(file_path: str, player_id: int) -> Any:
    module = load_bot_module(file_path)
    player_class = getattr(module, "Player", None)
    if player_class is None or not isinstance(player_class, type):
        raise TypeError("El archivo debe definir una clase llamada Player")

    player = player_class(player_id)
    if not callable(getattr(player, "play", None)):
        raise TypeError("La clase Player debe tener un método play(board)")
    return player


def bot_process_main(file_path: str, player_id: int, conn: Any) -> None:
    """Ciclo de vida de un bot durante una partida."""
    try:
        player = _instantiate_player(file_path, player_id)
    except BaseException as exc:
        _safe_send(
            conn,
            {"type": "error", "error": _format_traceback(exc)},
        )
        conn.close()
        return

    if not _safe_send(conn, {"type": "ready"}):
        conn.close()
        return

    while True:
        try:
            message = conn.recv()
        except (EOFError, OSError):
            break
        except BaseException:
            break

        if not isinstance(message, dict) or message.get("type") != "turn":
            break

        matrix = message.get("board")
        if not isinstance(matrix, list):
            _safe_send(conn, {"type": "result", "ok": False, "kind": "exception",
                              "error": "El referee envió un tablero inválido"})
            break

        original = copy.deepcopy(matrix)
        try:
            board = HexBoard(copy.deepcopy(matrix))
            move = player.play(board)
            tampered = board.board != original or board.size != len(original)
        except BaseException as exc:
            _safe_send(
                conn,
                {
                    "type": "result",
                    "ok": False,
                    "kind": "exception",
                    "error": _format_traceback(exc),
                },
            )
            break

        if not _safe_send(
            conn,
            {
                "type": "result",
                "ok": True,
                "move": move,
                "tampered": tampered,
            },
        ):
            break

    conn.close()


def validate_process_main(file_path: str, conn: Any) -> None:
    """Comprueba que el archivo se puede importar y que Player(1) se instancia."""
    try:
        _instantiate_player(file_path, 1)
    except BaseException as exc:
        _safe_send(conn, {"ok": False, "error": _format_traceback(exc)})
    else:
        _safe_send(conn, {"ok": True})
    finally:
        conn.close()
