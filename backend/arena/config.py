"""Configuración de la arena, leída de variables de entorno."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} debe ser un entero, se recibió {raw!r}") from exc


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "si", "sí", "on"}


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if not raw:
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


class Settings:
    """Valores configurables de la aplicación."""

    def __init__(self) -> None:
        self.base_dir = BASE_DIR
        self.data_dir = DATA_DIR
        self.database_url = os.getenv("ARENA_DATABASE_URL") or (
            f"sqlite:///{(DATA_DIR / 'arena.db').as_posix()}"
        )
        self.bots_dir = Path(os.getenv("ARENA_BOTS_DIR") or (DATA_DIR / "bots"))
        self.seed_house_bot = _env_bool("ARENA_SEED_HOUSE_BOT", True)

        self.max_bot_file_bytes = _env_int("ARENA_MAX_BOT_FILE_BYTES", 256 * 1024)
        self.bot_validation_timeout_ms = _env_int("ARENA_BOT_VALIDATION_TIMEOUT_MS", 10_000)
        self.bot_startup_timeout_ms = _env_int("ARENA_BOT_STARTUP_TIMEOUT_MS", 15_000)

        self.min_board_size = _env_int("ARENA_MIN_BOARD_SIZE", 3)
        self.max_board_size = _env_int("ARENA_MAX_BOARD_SIZE", 15)
        self.default_board_size = _env_int("ARENA_DEFAULT_BOARD_SIZE", 7)
        self.min_time_limit_ms = _env_int("ARENA_MIN_TIME_LIMIT_MS", 100)
        self.max_time_limit_ms = _env_int("ARENA_MAX_TIME_LIMIT_MS", 30_000)
        self.default_time_limit_ms = _env_int("ARENA_DEFAULT_TIME_LIMIT_MS", 30_000)

        self.elo_initial = float(os.getenv("ARENA_ELO_INITIAL", "1500"))
        self.elo_k = float(os.getenv("ARENA_ELO_K", "32"))

        self.cors_origins = _env_list(
            "ARENA_CORS_ORIGINS",
            ["http://localhost:5173", "http://127.0.0.1:5173"],
        )

    def ensure_directories(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.bots_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
