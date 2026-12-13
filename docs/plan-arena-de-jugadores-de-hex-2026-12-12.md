# Plan: subir jugadores de Hex, enfrentarlos y ranking

Estado: implementado. Ver `README.md` y `backend/ReadMe.md`.
Última actualización: 2026-12-12.

## 1. Objetivo

Permitir que las personas suban jugadores (bots) de Hex, que se enfrenten entre ellos y que exista un ranking con los resultados.

## 2. Punto de partida

- `backend/`: API FastAPI con un solo endpoint, `POST /play/`, que calcula la jugada de un jugador fijo (`PlayerAdrIAn` en `backend/play/types/PlayerAdrIAn.py`).
- `frontend/`: plantilla base de Vite y React, sin páginas propias.
- No hay base de datos, motor de partidas ni tests.

## 3. Decisiones

| Tema | Decisión |
|---|---|
| Quién sube bots | Solo personas de confianza, por ahora |
| Formato del bot | Un único archivo `.py` con la clase `Player` que ya usa el proyecto |
| Tiempo por jugada | 30 segundos como máximo |
| Login | No se implementa por ahora |
| Reglas | Tablero de 7x7 (configurable), sin regla de intercambio |
| Emparejamiento | Un reto enfrenta dos bots en dos partidas, cambiando de color |
| Ranking | Elo (Hex no tiene empates), más victorias, derrotas y partidas jugadas |
| Base de datos | SQLite en un archivo, con SQLAlchemy y Alembic |
| Cola de partidas | En proceso dentro del backend |

### Contrato del bot

```python
class Player:
    def __init__(self, player_id: int):  # 1 o 2
        ...

    def play(self, board: HexBoard) -> tuple:  # (fila, columna)
        ...
```

El jugador 1 conecta izquierda con derecha y el jugador 2 conecta arriba con abajo.

## 4. Arquitectura

- **Referee:** es el único dueño del tablero. Le entrega una copia a cada bot, valida la jugada y detecta la conexión ganadora.
- **Aislamiento:** cada bot corre en su propio proceso (`multiprocessing`). Si un bot se cuelga, el referee termina el proceso y pierde la partida.
- **Derrota automática:** por jugada inválida (casilla ocupada o fuera del tablero), por pasar del tiempo, por lanzar una excepción o por alterar el tablero que recibió.
- **Partidas en segundo plano:** crear un reto devuelve el id de la partida de inmediato y un worker la ejecuta. El frontend consulta el estado.

### Duración de las partidas

Una partida de 7x7 tiene hasta 49 jugadas. Con 30 segundos por jugada, en el peor caso una partida supera los 20 minutos y un reto de dos partidas se acerca a los 50 minutos. Por eso las partidas van a una cola y el frontend consulta el estado en vez de esperar una respuesta.

## 5. Modelo de datos

| Tabla | Campos principales |
|---|---|
| `bots` | id, name, version, file_path, token_hash, status |
| `matches` | id, bot1_id, bot2_id, board_size, time_limit_ms, status, winner_bot_id, end_reason, moves |
| `bot_stats` | bot_id, rating, wins, losses, games |

## 6. API

| Método y ruta | Función | Requiere token |
|---|---|---|
| `POST /bots` | Subir un `.py` | No |
| `GET /bots` | Listar bots | No |
| `GET /bots/{id}` | Consultar un bot | No |
| `DELETE /bots/{id}` | Borrar un bot | Sí |
| `PUT /bots/{id}` | Subir una versión nueva | Sí |
| `POST /matches` | Enfrentar dos bots | No |
| `GET /matches/{id}` | Estado, resultado y jugadas | No |
| `GET /leaderboard` | Ranking | No |

El endpoint actual `POST /play/` se conserva.

### Bots sin login

Sin login, cualquiera podría borrar o sobrescribir el bot de otra persona. Para evitarlo:

- Al subir un bot, la API devuelve un token secreto que solo se muestra esa vez.
- Ese token es obligatorio para borrar el bot o subir una versión nueva.
- Retar bots y consultar el ranking no requieren token.

## 7. Fases

1. **Base:** SQLite, migraciones, configuración, estructura de carpetas y tests.
2. **Subida de bots:** subir el `.py`, validarlo y generar el token. `PlayerAdrIAn` queda como bot de la casa.
3. **Motor de partidas:** referee, procesos aislados con 30 segundos por jugada, cola en segundo plano.
4. **Ranking:** Elo y endpoint del leaderboard.
5. **Frontend:** leaderboard, lista de bots, retos y vista de partida con el tablero hexagonal.
6. **Más adelante:** límites de subida y de retos, torneos todos contra todos.

## 8. Correcciones previas en el código actual

- **`HexBoard.clone()` genera una copia inválida:** pasa un entero al constructor en vez del tablero. El referee depende de copiar el tablero, así que hay que arreglarlo antes de la fase 3.
- **`HexBoard.check_connection()` no devuelve `False` de forma explícita:** devuelve `None` cuando no hay conexión. Funciona, pero conviene corregirlo antes de reutilizarlo.

## 9. Pendientes de decisión

- **Decidido:** se mantiene el token para borrar y actualizar bots. Se envía en
  la cabecera `X-Bot-Token`, se guarda solo su hash y se muestra una única vez al
  subir el bot. El bot de la casa no se puede modificar ni borrar.
