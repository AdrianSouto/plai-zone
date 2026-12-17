"""Referee de Hex: dueño del tablero y de la validación de cada jugada."""

from __future__ import annotations

import multiprocessing
import operator
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable

from play.types.HexBoard import DisjointSet, HexBoard

from .bot_worker import bot_process_main
from .config import settings
from .constants import (
    PLAYER_ONE,
    PLAYER_TWO,
    REASON_BOARD_FULL,
    REASON_CANCELLED,
    REASON_CONNECTION,
    REASON_CRASH,
    REASON_EXCEPTION,
    REASON_INVALID_MOVE,
    REASON_STARTUP,
    REASON_TAMPERED,
    REASON_TIMEOUT,
)


@dataclass
class MoveRecord:
    number: int
    player: int
    row: int
    col: int
    elapsed_ms: int


@dataclass
class GameResult:
    winner_player: int | None
    loser_player: int | None
    end_reason: str
    detail: str | None
    moves: list[MoveRecord]


class BotProcess:
    """Un bot corriendo en su propio proceso, con un pipe para hablarle."""

    def __init__(self, file_path: str, player_id: int) -> None:
        self.file_path = file_path
        self.player_id = player_id
        self._context = multiprocessing.get_context("spawn")
        self._parent_conn: Any = None
        self._process: multiprocessing.Process | None = None

    def start(self) -> str | None:
        """Arranca el bot. Devuelve un mensaje de error o None."""
        parent_conn, child_conn = self._context.Pipe()
        process = self._context.Process(
            target=bot_process_main,
            args=(self.file_path, self.player_id, child_conn),
            daemon=True,
        )
        try:
            process.start()
        except BaseException as exc:
            parent_conn.close()
            child_conn.close()
            return f"No se pudo iniciar el proceso: {exc}"

        child_conn.close()
        self._parent_conn = parent_conn
        self._process = process

        outcome = self._wait_for_message(settings.bot_startup_timeout_ms / 1000.0, None)
        if outcome == "timeout":
            self.kill()
            return "El bot no terminó de cargar dentro del tiempo permitido."
        if outcome == "crash":
            self.kill()
            return "El proceso del bot terminó durante la carga."
        if outcome == "cancelled":
            self.kill()
            return "La partida se canceló durante la carga."
        if isinstance(outcome, dict):
            if outcome.get("type") == "ready":
                return None
            error = str(outcome.get("error") or "Error desconocido al cargar el bot.")
            self.kill()
            return error
        self.kill()
        return "El bot envió una respuesta inesperada al cargar."

    def request_move(
        self,
        board: list[list[int]],
        timeout_ms: int,
        cancel_event: threading.Event | None,
    ) -> tuple[str, Any]:
        """Pide una jugada. Devuelve (tipo, dato)."""
        if self._parent_conn is None or self._process is None:
            return "crash", "El proceso del bot no está disponible."

        try:
            self._parent_conn.send({"type": "turn", "board": [row[:] for row in board]})
        except (BrokenPipeError, EOFError, OSError):
            return "crash", "No se pudo enviar el tablero al bot."
        except BaseException as exc:
            return "crash", f"No se pudo enviar el tablero al bot: {exc}"

        outcome = self._wait_for_message(timeout_ms / 1000.0, cancel_event)
        if outcome == "timeout":
            self.kill()
            return "timeout", None
        if outcome == "crash":
            return "crash", "El proceso del bot terminó sin devolver una jugada."
        if outcome == "cancelled":
            return "cancelled", None
        if not isinstance(outcome, dict):
            return "crash", "El bot envió una respuesta inesperada."

        if outcome.get("type") == "error":
            return "exception", str(outcome.get("error") or "Error desconocido.")
        if outcome.get("type") != "result":
            return "crash", "El bot envió una respuesta inesperada."

        if outcome.get("ok") is False:
            return "exception", str(outcome.get("error") or "El bot lanzó una excepción.")
        if outcome.get("tampered") is True:
            return "tampered", "El bot modificó el tablero que recibió."
        return "move", outcome.get("move")

    def _wait_for_message(
        self,
        timeout_seconds: float,
        cancel_event: threading.Event | None,
    ) -> dict[str, Any] | str:
        assert self._parent_conn is not None
        assert self._process is not None
        deadline = time.monotonic() + timeout_seconds

        while True:
            if self._parent_conn.poll(0.05):
                try:
                    return self._parent_conn.recv()
                except (EOFError, OSError):
                    return "crash"
                except BaseException:
                    return "crash"

            if not self._process.is_alive():
                if self._parent_conn.poll(0.2):
                    try:
                        return self._parent_conn.recv()
                    except (EOFError, OSError):
                        return "crash"
                    except BaseException:
                        return "crash"
                return "crash"

            if cancel_event is not None and cancel_event.is_set():
                return "cancelled"

            if time.monotonic() >= deadline:
                return "timeout"

    def kill(self) -> None:
        if self._process is not None:
            if self._process.is_alive():
                self._process.terminate()
                self._process.join(1)
            if self._process.is_alive():
                self._process.kill()
                self._process.join(1)
        if self._parent_conn is not None:
            try:
                self._parent_conn.close()
            except BaseException:
                pass
        self._parent_conn = None
        self._process = None

    def stop(self) -> None:
        if self._process is not None and self._process.is_alive() and self._parent_conn is not None:
            try:
                self._parent_conn.send({"type": "stop"})
            except BaseException:
                pass
            self._process.join(0.2)
        self.kill()


def _normalize_move(
    move: Any, board: HexBoard
) -> tuple[tuple[int, int] | None, str | None]:
    if not isinstance(move, (list, tuple)) or len(move) != 2:
        return None, f"Se esperaba una tupla (fila, columna), se recibió {move!r}."

    row_raw, col_raw = move
    if isinstance(row_raw, bool) or isinstance(col_raw, bool):
        return None, "La fila y la columna deben ser enteros."
    try:
        row = operator.index(row_raw)
        col = operator.index(col_raw)
    except TypeError:
        return None, "La fila y la columna deben ser enteros."

    if not board.is_valid((row, col)):
        return None, f"La casilla ({row}, {col}) está fuera del tablero."
    if board.board[row][col] != 0:
        return None, f"La casilla ({row}, {col}) ya está ocupada."
    return (row, col), None


def play_game(
    player_files: dict[int, str],
    board_size: int,
    time_limit_ms: int,
    cancel_event: threading.Event | None = None,
    on_move: Callable[[MoveRecord], None] | None = None,
) -> GameResult:
    """Juega una partida completa y devuelve el resultado.

    El referee es el único que modifica el tablero oficial. A cada bot se le
    entrega una copia y su jugada se valida antes de aplicarla.
    """
    if set(player_files) != {PLAYER_ONE, PLAYER_TWO}:
        raise ValueError("Se necesitan los archivos de los jugadores 1 y 2")

    if board_size < settings.min_board_size:
        raise ValueError(f"El tablero mínimo es {settings.min_board_size}x{settings.min_board_size}")

    board = HexBoard([[0 for _ in range(board_size)] for _ in range(board_size)])
    connections = DisjointSet(board_size)
    moves: list[MoveRecord] = []
    processes: dict[int, BotProcess] = {}
    startup_errors: dict[int, str] = {}

    try:
        for player_id in (PLAYER_ONE, PLAYER_TWO):
            if cancel_event is not None and cancel_event.is_set():
                return GameResult(None, None, REASON_CANCELLED, "La partida se canceló.", moves)
            bot = BotProcess(player_files[player_id], player_id)
            error = bot.start()
            if error:
                startup_errors[player_id] = error
                bot.kill()
            else:
                processes[player_id] = bot

        if startup_errors:
            for bot in processes.values():
                bot.stop()
            if len(startup_errors) == 2:
                detail = " | ".join(
                    f"Jugador {player}: {error}" for player, error in startup_errors.items()
                )
                return GameResult(None, None, REASON_STARTUP, detail, moves)

            loser_player = next(iter(startup_errors))
            winner_player = PLAYER_TWO if loser_player == PLAYER_ONE else PLAYER_ONE
            return GameResult(
                winner_player,
                loser_player,
                REASON_STARTUP,
                startup_errors[loser_player],
                moves,
            )

        current = PLAYER_ONE
        for number in range(1, board_size * board_size + 1):
            if cancel_event is not None and cancel_event.is_set():
                return GameResult(None, None, REASON_CANCELLED, "La partida se canceló.", moves)

            bot = processes[current]
            started = time.perf_counter()
            kind, payload = bot.request_move(board.board, time_limit_ms, cancel_event)
            elapsed_ms = int((time.perf_counter() - started) * 1000)

            if kind == "timeout":
                return GameResult(
                    PLAYER_TWO if current == PLAYER_ONE else PLAYER_ONE,
                    current,
                    REASON_TIMEOUT,
                    None,
                    moves,
                )
            if kind == "cancelled":
                return GameResult(None, None, REASON_CANCELLED, "La partida se canceló.", moves)
            if kind == "crash":
                return GameResult(
                    PLAYER_TWO if current == PLAYER_ONE else PLAYER_ONE,
                    current,
                    REASON_CRASH,
                    str(payload) if payload else None,
                    moves,
                )
            if kind == "exception":
                return GameResult(
                    PLAYER_TWO if current == PLAYER_ONE else PLAYER_ONE,
                    current,
                    REASON_EXCEPTION,
                    str(payload) if payload else None,
                    moves,
                )
            if kind == "tampered":
                return GameResult(
                    PLAYER_TWO if current == PLAYER_ONE else PLAYER_ONE,
                    current,
                    REASON_TAMPERED,
                    str(payload) if payload else None,
                    moves,
                )

            move, error = _normalize_move(payload, board)
            if error is not None or move is None:
                return GameResult(
                    PLAYER_TWO if current == PLAYER_ONE else PLAYER_ONE,
                    current,
                    REASON_INVALID_MOVE,
                    error,
                    moves,
                )

            row, col = move
            board.place_piece(row, col, current)
            connections.merge_neighbors(board.board, row, col)
            record = MoveRecord(
                number=number,
                player=current,
                row=row,
                col=col,
                elapsed_ms=elapsed_ms,
            )
            moves.append(record)
            if on_move is not None:
                on_move(record)

            if connections.has_connection(row, col, current):
                return GameResult(
                    current,
                    PLAYER_TWO if current == PLAYER_ONE else PLAYER_ONE,
                    REASON_CONNECTION,
                    None,
                    moves,
                )

            current = PLAYER_TWO if current == PLAYER_ONE else PLAYER_ONE

        return GameResult(
            None,
            None,
            REASON_BOARD_FULL,
            "El tablero se llenó sin una conexión ganadora.",
            moves,
        )
    finally:
        for bot in processes.values():
            bot.kill()
