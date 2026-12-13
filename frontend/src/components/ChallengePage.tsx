import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { createMatch, fetchMatches } from '../api'
import { formatDate, formatRating, formatSeconds } from '../format'
import type { Bot, MatchSummary } from '../types'
import { StatusPill } from './StatusPill'

interface ChallengePageProps {
  bots: Bot[]
  onCreated: (matchId: number) => void
  onOpenMatch: (matchId: number) => void
}

export function ChallengePage({ bots, onCreated, onOpenMatch }: ChallengePageProps) {
  const [bot1Id, setBot1Id] = useState<number | null>(null)
  const [bot2Id, setBot2Id] = useState<number | null>(null)
  const [boardSize, setBoardSize] = useState(7)
  const [timeSeconds, setTimeSeconds] = useState(30)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')
  const [recent, setRecent] = useState<MatchSummary[] | null>(null)
  const [recentError, setRecentError] = useState('')
  const [recentLoading, setRecentLoading] = useState(false)

  const effectiveBot1 = bots.find((bot) => bot.id === bot1Id) ?? bots[0] ?? null
  const effectiveBot2 =
    bots.find((bot) => bot.id === bot2Id && bot.id !== effectiveBot1?.id) ??
    bots.find((bot) => bot.id !== effectiveBot1?.id) ??
    null

  const loadRecent = useCallback(async () => {
    setRecentLoading(true)
    setRecentError('')
    try {
      setRecent(await fetchMatches(12))
    } catch (cause) {
      setRecentError(cause instanceof Error ? cause.message : 'No se pudo cargar el historial.')
    } finally {
      setRecentLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadRecent()
  }, [loadRecent])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (!effectiveBot1 || !effectiveBot2) {
      setError('Necesitas dos bots activos para crear un reto.')
      return
    }
    if (effectiveBot1.id === effectiveBot2.id) {
      setError('Elige dos bots distintos.')
      return
    }
    if (!Number.isInteger(boardSize) || boardSize < 3 || boardSize > 15) {
      setError('El tablero debe medir entre 3 y 15 casillas por lado.')
      return
    }
    if (!Number.isInteger(timeSeconds) || timeSeconds < 1 || timeSeconds > 30) {
      setError('El tiempo por jugada debe estar entre 1 y 30 segundos.')
      return
    }
    setCreating(true)
    try {
      const match = await createMatch({
        bot1_id: effectiveBot1.id,
        bot2_id: effectiveBot2.id,
        board_size: boardSize,
        time_limit_ms: timeSeconds * 1000,
      })
      onCreated(match.id)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'No se pudo crear el reto.')
    } finally {
      setCreating(false)
    }
  }

  return (
    <section className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Nuevo reto</p>
          <h1>Enfrenta dos bots</h1>
          <p className="lede">
            Dos partidas, colores cambiados. El reto entra en cola y puedes seguir
            su estado en vivo desde la vista de la partida.
          </p>
        </div>
        <button
          className="btn"
          type="button"
          onClick={() => void loadRecent()}
          disabled={recentLoading}
        >
          {recentLoading ? 'Actualizando…' : 'Actualizar historial'}
        </button>
      </header>

      <div className="challenge-layout">
        <div className="panel form-panel">
          <div className="panel-head">
            <h2>Configurar reto</h2>
            <span className="panel-hint">2 partidas</span>
          </div>

          {bots.length < 2 ? (
            <div className="empty-panel compact">
              <h2>Faltan bots</h2>
              <p>Necesitas al menos dos bots activos para crear un reto.</p>
              <a className="btn btn-primary" href="#/bots">
                Subir bots
              </a>
            </div>
          ) : (
            <form onSubmit={(event) => void handleSubmit(event)} className="stack">
              <div className="field">
                <label htmlFor="bot1">Bot A · jugador 1 en la primera partida</label>
                <select
                  id="bot1"
                  value={effectiveBot1?.id ?? ''}
                  onChange={(event) => {
                    const value = Number(event.target.value)
                    setBot1Id(value)
                    if (value === effectiveBot2?.id) {
                      setBot2Id(null)
                    }
                  }}
                >
                  {bots.map((bot) => (
                    <option key={bot.id} value={bot.id}>
                      {bot.name} · {formatRating(bot.rating)} Elo
                    </option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label htmlFor="bot2">Bot B · jugador 2 en la primera partida</label>
                <select
                  id="bot2"
                  value={effectiveBot2?.id ?? ''}
                  onChange={(event) => setBot2Id(Number(event.target.value))}
                >
                  {bots
                    .filter((bot) => bot.id !== effectiveBot1?.id)
                    .map((bot) => (
                      <option key={bot.id} value={bot.id}>
                        {bot.name} · {formatRating(bot.rating)} Elo
                      </option>
                    ))}
                </select>
              </div>

              <div className="field-row">
                <div className="field">
                  <label htmlFor="board-size">Tablero</label>
                  <input
                    id="board-size"
                    type="number"
                    min={3}
                    max={15}
                    required
                    value={boardSize}
                    onChange={(event) => setBoardSize(Number(event.target.value))}
                  />
                  <span className="field-hint">{boardSize} × {boardSize}</span>
                </div>
                <div className="field">
                  <label htmlFor="time-limit">Tiempo por jugada</label>
                  <input
                    id="time-limit"
                    type="number"
                    min={1}
                    max={30}
                    required
                    value={timeSeconds}
                    onChange={(event) => setTimeSeconds(Number(event.target.value))}
                  />
                  <span className="field-hint">{timeSeconds} s</span>
                </div>
              </div>

              <div className="versus-preview">
                <div className="versus-side">
                  <span className="dot p1" />
                  <div>
                    <strong>{effectiveBot1?.name ?? '—'}</strong>
                    <small>{effectiveBot1 ? `${formatRating(effectiveBot1.rating)} Elo` : ''}</small>
                  </div>
                  <em>Jugador 1 · izquierda ↔ derecha</em>
                </div>
                <span className="versus-mark">VS</span>
                <div className="versus-side right">
                  <span className="dot p2" />
                  <div>
                    <strong>{effectiveBot2?.name ?? '—'}</strong>
                    <small>{effectiveBot2 ? `${formatRating(effectiveBot2.rating)} Elo` : ''}</small>
                  </div>
                  <em>Jugador 2 · arriba ↕ abajo</em>
                </div>
              </div>

              <p className="form-note">
                En la partida 2 se intercambian los colores: el bot A juega como
                jugador 2 y el bot B como jugador 1.
              </p>

              {error && <div className="alert alert-error">{error}</div>}

              <button className="btn btn-primary" type="submit" disabled={creating}>
                {creating ? 'Creando reto…' : 'Crear reto'}
              </button>
            </form>
          )}
        </div>

        <div className="panel recent-panel">
          <div className="panel-head">
            <h2>Retos recientes</h2>
            <span className="panel-hint">{recent?.length ?? 0}</span>
          </div>
          {recentError && <div className="alert alert-error">{recentError}</div>}
          {recent === null ? (
            <div className="loading-panel">Cargando historial…</div>
          ) : recent.length === 0 ? (
            <div className="empty-panel compact">
              <p>Todavía no se ha jugado ningún reto.</p>
            </div>
          ) : (
            <ul className="match-list">
              {recent.map((match) => (
                <li key={match.id}>
                  <button
                    type="button"
                    className="match-row"
                    onClick={() => onOpenMatch(match.id)}
                  >
                    <div className="match-row-main">
                      <span className="match-id">#{match.id}</span>
                      <span className="match-names">
                        <strong>{match.bot1.name}</strong>
                        <span className="match-score">
                          {match.score_bot1} – {match.score_bot2}
                        </span>
                        <strong>{match.bot2.name}</strong>
                      </span>
                      <StatusPill status={match.status} pulse />
                    </div>
                    <div className="match-row-meta">
                      <span>{match.board_size}×{match.board_size}</span>
                      <span>{formatSeconds(match.time_limit_ms)} por jugada</span>
                      <span>{formatDate(match.created_at)}</span>
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  )
}
