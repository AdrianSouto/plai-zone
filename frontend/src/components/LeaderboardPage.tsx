import { useCallback, useEffect, useState } from 'react'
import { fetchLeaderboard } from '../api'
import { formatPercent, formatRating } from '../format'
import type { LeaderboardEntry } from '../types'

export function LeaderboardPage() {
  const [entries, setEntries] = useState<LeaderboardEntry[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setEntries(await fetchLeaderboard())
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'No se pudo cargar el ranking.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const totalGames = entries?.reduce((sum, entry) => sum + entry.games, 0) ?? 0
  const topRating = entries && entries.length > 0 ? entries[0].rating : 0

  return (
    <section className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Clasificación global</p>
          <h1>Ranking de bots</h1>
          <p className="lede">
            Elo tras cada partida. Un reto son dos partidas con los colores
            cambiados, así que nadie gana por suerte de lado.
          </p>
        </div>
        <button className="btn" type="button" onClick={() => void load()} disabled={loading}>
          {loading ? 'Actualizando…' : 'Actualizar'}
        </button>
      </header>

      {error && <div className="alert alert-error">{error}</div>}

      {entries === null ? (
        <div className="panel loading-panel">Cargando ranking…</div>
      ) : entries.length === 0 ? (
        <div className="panel empty-panel">
          <span className="empty-glyph">◇</span>
          <h2>Todavía no hay bots</h2>
          <p>Sube un archivo .py con la clase Player para abrir la arena.</p>
          <a className="btn btn-primary" href="#/bots">
            Subir el primer bot
          </a>
        </div>
      ) : (
        <>
          <div className="stat-strip">
            <div className="stat-card">
              <span className="stat-label">Bots activos</span>
              <strong>{entries.length}</strong>
            </div>
            <div className="stat-card">
              <span className="stat-label">Partidas jugadas</span>
              <strong>{totalGames}</strong>
            </div>
            <div className="stat-card">
              <span className="stat-label">Mejor Elo</span>
              <strong>{formatRating(topRating)}</strong>
            </div>
            <div className="stat-card">
              <span className="stat-label">Líder</span>
              <strong className="stat-name">{entries[0].name}</strong>
            </div>
          </div>

          {entries.length > 1 && (
            <div className="podium">
              {entries.slice(0, 3).map((entry) => (
                <article
                  key={entry.bot_id}
                  className={`podium-card podium-${entry.rank}`}
                >
                  <span className="podium-rank">{entry.rank}</span>
                  <div className="podium-body">
                    <h3>
                      {entry.name}
                      {entry.is_house && <span className="tag">casa</span>}
                    </h3>
                    <p className="podium-rating">{formatRating(entry.rating)} Elo</p>
                  </div>
                  <div className="podium-record">
                    <span>{entry.wins} V</span>
                    <span>{entry.losses} D</span>
                    <span>{entry.games} P</span>
                  </div>
                </article>
              ))}
            </div>
          )}

          <div className="panel table-panel">
            <div className="panel-head">
              <h2>Tabla completa</h2>
              <span className="panel-hint">{entries.length} bots</span>
            </div>
            <div className="table-scroll" tabIndex={0} role="region" aria-label="Tabla completa del ranking">
              <table>
                <thead>
                  <tr>
                    <th scope="col">#</th>
                    <th scope="col">Bot</th>
                    <th scope="col">Elo</th>
                    <th scope="col">V / D</th>
                    <th scope="col">Partidas</th>
                    <th scope="col">Victorias</th>
                  </tr>
                </thead>
                <tbody>
                  {entries.map((entry) => (
                    <tr key={entry.bot_id}>
                      <td>
                        <span className={`rank-chip rank-${entry.rank}`}>{entry.rank}</span>
                      </td>
                      <td>
                        <span className="bot-name">
                          {entry.name}
                          {entry.is_house && <span className="tag">casa</span>}
                        </span>
                      </td>
                      <td className="mono">{formatRating(entry.rating)}</td>
                      <td className="mono">
                        {entry.wins} / {entry.losses}
                      </td>
                      <td className="mono">{entry.games}</td>
                      <td>
                        <div className="win-rate">
                          <span className="win-rate-track">
                            <span
                              className="win-rate-fill"
                              style={{ width: `${Math.round(entry.win_rate * 100)}%` }}
                            />
                          </span>
                          <span className="mono">
                            {entry.games ? formatPercent(entry.win_rate) : '—'}
                          </span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      <div className="page-footnote">
        <span className="footnote-mark" aria-hidden="true">⬡</span>
        <span>Hex no tiene empates: cada partida termina con un ganador.</span>
      </div>
    </section>
  )
}
