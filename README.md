# Hex Arena

Arena de bots de Hex: sube jugadores en Python, enfréntalos en retos de dos
partidas y sigue el ranking Elo.

- `backend/`: FastAPI + SQLite + SQLAlchemy + Alembic, referee con procesos
  aislados, cola de retos en segundo plano.
- `frontend/`: React + TypeScript + Vite (ranking, bots, retos y visor de
  partidas con tablero hexagonal).
- `docs/plan-arena-de-jugadores-de-hex-2026-12-12.md`: plan de la
  implementación.

## Arranque

Backend (Python 3.12, la versión probada):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
pnpm install
pnpm dev
```

Abre <http://127.0.0.1:5173>. Vite redirige `/bots`, `/matches` y
`/leaderboard` al backend en el puerto 8000. La API está documentada en
<http://127.0.0.1:8000/docs>.

## Tests y build

```bash
cd backend
.venv\Scripts\python.exe -m pytest -q

cd frontend
pnpm lint
pnpm build
```

## Cómo funciona un reto

Cada reto son dos partidas con los colores cambiados. Cada bot corre en su
propio proceso con un límite de 30 segundos por jugada. El referee es el único
dueño del tablero: una jugada inválida, una excepción, un timeout o alterar el
tablero hacen perder la partida. El resultado mueve el Elo de ambos bots.

Empieza subiendo un `.py` con una clase `Player` en la pestaña **Bots**. El
contrato y la API completa están en [`backend/ReadMe.md`](backend/ReadMe.md).

> Los bots ejecutan código arbitrario. Sube solo bots de personas de confianza:
> el aislamiento en procesos protege la partida, no la máquina.
