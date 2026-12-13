"""Valores de estado usados en la base de datos y en la API."""

# Bots
BOT_ACTIVE = "active"
BOT_DELETED = "deleted"

# Retos (matches)
MATCH_QUEUED = "queued"
MATCH_RUNNING = "running"
MATCH_FINISHED = "finished"
MATCH_FAILED = "failed"

# Partidas (cada reto tiene dos)
GAME_PENDING = "pending"
GAME_RUNNING = "running"
GAME_FINISHED = "finished"
GAME_FAILED = "failed"

# Motivos de fin de partida
REASON_CONNECTION = "connection"
REASON_TIMEOUT = "timeout"
REASON_INVALID_MOVE = "invalid_move"
REASON_EXCEPTION = "exception"
REASON_TAMPERED = "tampered"
REASON_CRASH = "crash"
REASON_STARTUP = "startup_failure"
REASON_BOARD_FULL = "board_full"
REASON_CANCELLED = "cancelled"
REASON_INTERRUPTED = "interrupted"
REASON_FINISHED = "finished"
REASON_DRAW = "draw"
REASON_FAILED = "failed"

# Elo
PLAYER_ONE = 1  # conecta izquierda con derecha
PLAYER_TWO = 2  # conecta arriba con abajo
