"""Cola en proceso para ejecutar retos en segundo plano."""

from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Iterable

from .runner import mark_match_failed, run_match

logger = logging.getLogger(__name__)


class MatchQueue:
    def __init__(self) -> None:
        self._queue: queue.Queue[int | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()

    @property
    def pending(self) -> int:
        return self._queue.qsize()

    def start(self, initial_ids: Iterable[int] = ()) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                for match_id in initial_ids:
                    self.enqueue(match_id)
                return

            self._stop.clear()
            self._queue = queue.Queue()
            self._thread = threading.Thread(
                target=self._run,
                name="arena-match-worker",
                daemon=True,
            )
            self._thread.start()
            logger.info("Cola de retos iniciada")

        for match_id in initial_ids:
            self.enqueue(match_id)

    def enqueue(self, match_id: int) -> None:
        if self._stop.is_set():
            logger.warning("Se ignoró el reto %s porque la cola está detenida", match_id)
            return
        logger.info("Reto %s encolado", match_id)
        self._queue.put(match_id)

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        self._queue.put(None)
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout)
        self._thread = None
        logger.info("Cola de retos detenida")

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                match_id = self._queue.get(timeout=0.25)
            except queue.Empty:
                continue

            try:
                if match_id is None:
                    if self._stop.is_set():
                        break
                    continue
                if self._stop.is_set():
                    break
                logger.info("Ejecutando reto %s", match_id)
                run_match(match_id, self._stop)
            except BaseException:
                logger.exception("Error ejecutando el reto %s", match_id)
                if match_id is not None:
                    try:
                        mark_match_failed(
                            match_id,
                            "Error interno del referee. Revisa los registros del backend.",
                        )
                    except BaseException:
                        logger.exception("No se pudo marcar el reto %s como fallido", match_id)
            finally:
                self._queue.task_done()


match_queue = MatchQueue()
