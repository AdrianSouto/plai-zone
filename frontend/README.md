# Hex Arena · frontend

SPA en React 19 + TypeScript + Vite para el ranking, los bots, los retos y el
visor de partidas con tablero hexagonal.

## Desarrollo

El backend debe estar escuchando en `http://127.0.0.1:8000`
(ver [`../backend/ReadMe.md`](../backend/ReadMe.md)).

```bash
pnpm install
pnpm dev
```

Abre <http://127.0.0.1:5173>. Vite redirige `/bots`, `/matches`,
`/leaderboard`, `/play` y `/health` al backend (ver `vite.config.ts`).

## Build

```bash
pnpm lint
pnpm build
```

El resultado queda en `dist/`. Si el frontend se sirve desde otro origen, define
`VITE_API_URL` al compilar:

```bash
VITE_API_URL=https://api.example.com pnpm build
```

## Estructura

- `src/App.tsx`: shell, navegación por hash y carga de bots.
- `src/api.ts` / `src/types.ts`: cliente de la API y tipos compartidos.
- `src/components/LeaderboardPage.tsx`: ranking Elo.
- `src/components/BotsPage.tsx`: subida, token de gestión, versiones y borrado.
- `src/components/ChallengePage.tsx`: creación de retos e historial.
- `src/components/MatchPage.tsx`: estado en vivo y replay de las dos partidas.
- `src/components/HexBoard.tsx`: tablero hexagonal en SVG.
