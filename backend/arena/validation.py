"""Validación de archivos de bots antes de aceptarlos."""

from __future__ import annotations

import ast
import multiprocessing
import time
from pathlib import Path
from typing import Any

from .bot_worker import validate_process_main
from .config import settings


def static_validate(source: str) -> str | None:
    """Valida sintaxis y la presencia de la clase Player."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        line = exc.lineno or "?"
        return f"El archivo no es Python válido (línea {line}): {exc.msg}"

    has_player = any(
        isinstance(node, ast.ClassDef) and node.name == "Player" for node in tree.body
    )
    if not has_player:
        return "El archivo debe definir una clase llamada Player."
    return None


def _terminate(process: multiprocessing.Process) -> None:
    if process.is_alive():
        process.terminate()
        process.join(1)
    if process.is_alive():
        process.kill()
        process.join(1)


def validate_bot_file(file_path: Path) -> str | None:
    """Carga el bot en un proceso aislado. Devuelve None si es válido."""
    context = multiprocessing.get_context("spawn")
    parent_conn, child_conn = context.Pipe()
    process = context.Process(
        target=validate_process_main,
        args=(str(file_path), child_conn),
        daemon=True,
    )

    try:
        process.start()
    except BaseException as exc:
        parent_conn.close()
        child_conn.close()
        return f"No se pudo iniciar el proceso de validación: {exc}"

    child_conn.close()
    deadline = time.monotonic() + settings.bot_validation_timeout_ms / 1000.0
    message: dict[str, Any] | str | None = None

    try:
        while True:
            if parent_conn.poll(0.05):
                try:
                    received = parent_conn.recv()
                except (EOFError, OSError):
                    message = "crash"
                else:
                    message = received if isinstance(received, dict) else "crash"
                break

            if not process.is_alive():
                if parent_conn.poll(0.2):
                    try:
                        received = parent_conn.recv()
                    except (EOFError, OSError):
                        message = "crash"
                    else:
                        message = received if isinstance(received, dict) else "crash"
                else:
                    message = "crash"
                break

            if time.monotonic() >= deadline:
                message = "timeout"
                break
    finally:
        _terminate(process)
        parent_conn.close()

    if message == "timeout":
        return (
            "El bot tardó demasiado en cargar "
            f"(más de {settings.bot_validation_timeout_ms} ms)."
        )
    if message == "crash":
        return "El bot terminó el proceso de validación sin responder."
    if not isinstance(message, dict):
        return "El proceso de validación devolvió una respuesta inesperada."
    if message.get("ok") is True:
        return None
    return str(message.get("error") or "El bot no pasó la validación.")
