# Hex Arena · API

API para subir bots de Hex, enfrentarlos en retos de dos partidas y mantener un
ranking Elo. Construida con FastAPI, SQLAlchemy, SQLite y Alembic.

## Arranque rápido

Requiere Python 3.12 (es la versión con la que se ha probado).

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements-dev.txt
uvicorn main:app --reload --port 8000
```

La primera vez, el arranque aplica las migraciones de Alembic, crea
`data/arena.db` y da de alta el bot de la casa (`PlayerAdrIAn`).

- Documentación interactiva: <http://127.0.0.1:8000/docs>
- Salud: `GET /health`

### Tests

```bash
cd backend
.venv\Scripts\python.exe -m pytest -q
```

Cubren el referee con procesos reales (timeout, jugada inválida, tablero
alterado, proceso caído), la subida y gestión de bots, el flujo completo de un
reto, Elo, leaderboard y las migraciones.

## Contrato del bot

Un bot es **un único archivo `.py`** que define una clase `Player`:

```python
class Player:
    def __init__(self, player_id: int):  # 1 o 2
        ...

    def play(self, board) -> tuple:       # (fila, columna), base 0
        return (0, 0)
```

- El jugador **1** conecta el borde izquierdo con el derecho.
- El jugador **2** conecta el borde superior con el inferior.
- `board` es una copia de `play.types.HexBoard.HexBoard`. Se puede importar:
  `from play.types.HexBoard import HexBoard`.
- La arena valida que el archivo se pueda importar y que `Player(1)` se pueda
  instanciar antes de aceptarlo.
- El tablero que recibe el bot es una copia. Si lo modifica, pierde la partida.
- Una jugada fuera del tablero, sobre una casilla ocupada, una excepción, un
  proceso que se cae o superar el tiempo por jugada también hacen perder.

### Cómo se juega un reto

Cada reto son **dos partidas**:

1. El bot A juega como jugador 1 y el bot B como jugador 2.
2. En la segunda partida se intercambian los colores.

Cada partida cuenta para Elo, victorias, derrotas y partidas jugadas. Un reto
puede terminar 2-0, 0-2 o 1-1 (empate del reto, sin empates por partida).

## Endpoints

| Método | Ruta | Descripción | Token |
|---|---|---|---|
| `POST` | `/bots` | Sube un `.py` (multipart: `name`, `file`) y devuelve el token una sola vez | No |
| `GET` | `/bots` | Lista bots activos con su Elo y récord | No |
| `GET` | `/bots/{id}` | Consulta un bot | No |
| `PUT` | `/bots/{id}` | Sube una versión nueva (multipart: `file`) | Sí |
| `DELETE` | `/bots/{id}` | Borra el bot (soft delete y elimina el archivo) | Sí |
| `POST` | `/matches` | Crea un reto y lo encola | No |
| `GET` | `/matches/{id}` | Estado, juegos, resultado y jugadas | No |
| `GET` | `/matches` | Historial reciente (`limit`, `status`) | No |
| `GET` | `/leaderboard` | Ranking Elo | No |
| `POST` | `/play/` | Endpoint original con `PlayerAdrIAn` | No |
| `GET` | `/health` | Estado de la API | No |

El token de gestión se envía en la cabecera `X-Bot-Token`. Solo se muestra al
subir el bot. No hay login: cualquiera puede subir y retar, pero solo quien
tiene el token puede actualizar o borrar un bot.

### Ejemplos

Subir un bot:

```bash
curl -F "name=MiBot" -F "file=@mi_bot.py" http://127.0.0.1:8000/bots
```

Crear un reto de 7×7 con 30 s por jugada:

```bash
curl -X POST http://127.0.0.1:8000/matches \
  -H "Content-Type: application/json" \
  -d '{"bot1_id": 1, "bot2_id": 2, "board_size": 7, "time_limit_ms": 30000}'
```

Consultar el estado (el frontend hace polling de esta ruta):

```bash
curl http://127.0.0.1:8000/matches/1
```

Subir una versión nueva o borrar:

```bash
curl -X PUT http://127.0.0.1:8000/bots/2 \
  -H "X-Bot-Token: <token>" \
  -F "file=@mi_bot_v2.py"

curl -X DELETE http://127.0.0.1:8000/bots/2 \
  -H "X-Bot-Token: <token>"
```

## Arquitectura

```
POST /bots ──► validación AST + import en subproceso ──► data/bots/*.py + DB
POST /matches ──► fila queued + 2 partidas ──► MatchQueue (thread)
                                             │
                                             ▼
                        run_match ──► referee (dueño del tablero)
                                             │
                          ┌──────────────────┴──────────────────┐
                          ▼                                     ▼
                 proceso bot 1 (spawn)                 proceso bot 2 (spawn)
                 Pipe: tablero copia                  Pipe: tablero copia
                 timeout / excepción / trampa          timeout / excepción / trampa
                          └──────────────────┬──────────────────┘
                                             ▼
                          jugada validada ──► tablero oficial
                                             ▼
                          conexión ganadora ──► moves + Elo
```

- **Referee**: único dueño del tablero. Aplica la jugada solo después de
  validarla y detecta la conexión.
- **Aislamiento**: cada bot corre en un proceso hijo (`multiprocessing`, spawn).
  Si se cuelga, el referee termina el proceso y pierde la partida.
- **Cola**: un worker en el propio backend ejecuta un reto a la vez. Crear un
  reto devuelve de inmediato; el frontend consulta `GET /matches/{id}`.
- **Movimientos en vivo**: cada jugada se guarda en `match_games.moves` para que
  el frontend pueda seguir el tablero durante la partida.
- **Reinicios**: los retos en cola se reencolan al arrancar. Los que estaban
  corriendo se marcan como interrumpidos.

## Modelo de datos

| Tabla | Contenido |
|---|---|
| `bots` | id, name, version, file_path, token_hash, status, is_house |
| `bot_stats` | bot_id, rating, wins, losses, games |
| `matches` | reto: bots, tablero, límite, estado, ganador, marcador |
| `match_games` | cada partida: colores, estado, ganador, motivo, jugadas JSON |

Las migraciones viven en `alembic/`. Se aplican automáticamente al arrancar;
también se pueden ejecutar a mano:

```bash
cd backend
.venv\Scripts\python.exe -m alembic upgrade head
```

## Configuración

Todas las variables son opcionales.

| Variable | Por defecto | Uso |
|---|---|---|
| `ARENA_DATABASE_URL` | `sqlite:///backend/data/arena.db` | Conexión SQLAlchemy |
| `ARENA_BOTS_DIR` | `backend/data/bots` | Archivos subidos |
| `ARENA_SEED_HOUSE_BOT` | `1` | Da de alta a `PlayerAdrIAn` |
| `ARENA_MAX_BOT_FILE_BYTES` | `262144` | Tamaño máximo del `.py` |
| `ARENA_BOT_VALIDATION_TIMEOUT_MS` | `10000` | Límite de la validación de subida |
| `ARENA_BOT_STARTUP_TIMEOUT_MS` | `15000` | Límite para cargar un bot en partida |
| `ARENA_MIN_BOARD_SIZE` / `ARENA_MAX_BOARD_SIZE` | `3` / `15` | Rango del tablero |
| `ARENA_DEFAULT_BOARD_SIZE` | `7` | Tablero por defecto |
| `ARENA_MIN_TIME_LIMIT_MS` / `ARENA_MAX_TIME_LIMIT_MS` | `100` / `30000` | Tiempo por jugada |
| `ARENA_DEFAULT_TIME_LIMIT_MS` | `30000` | Tiempo por defecto |
| `ARENA_ELO_INITIAL` | `1500` | Elo inicial |
| `ARENA_ELO_K` | `32` | Factor K del Elo |
| `ARENA_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes CORS |

## Notas de operación y seguridad

- **Solo personas de confianza deben subir bots.** El código se ejecuta en un
  proceso separado, pero no hay sandbox: un bot puede leer archivos, abrir
  sockets o consumir CPU y memoria. El aislamiento protege la partida, no la
  máquina.
- **Un solo worker de Uvicorn.** SQLite y la cola en proceso asumen una sola
  instancia. Para escalar haría falta una cola externa y bloqueo de la BD.
- **Un reto bloquea la cola mientras se juega.** Los siguientes quedan en
  `queued`; la UI lo muestra.
- **El bot de la casa no se puede modificar ni borrar** desde la API.
- **No hay login.** El token de gestión es la única protección de un bot.
- Límites de subida/retos por usuario, torneos y más métricas quedan para una
  fase posterior.
