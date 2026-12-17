import { useEffect, useState } from 'react'
import { fetchMatch } from '../api'
import { formatDate, formatRating, formatSeconds, reasonLabel } from '../format'
import type { Game, Match } from '../types'
import { HexBoard } from './HexBoard'
import { StatusPill } from './StatusPill'

interface MatchPageProps {
  matchId: number
  onBack: () => void
}

interface GameCardProps {
  game: Game
  match: Match
}

function GameCard({ game, match }: GameCardProps) {
  const [step, setStep] = useState<number | null>(null)
  const names: Record<number, string> = {
    [match.bot1.id]: match.bot1.name,
    [match.bot2.id]: match.bot2.name,
  }
  const player1Name = names[game.player1_bot_id] ?? `Bot ${game.player1_bot_id}`
  const player2Name = names[game.player2_bot_id] ?? `Bot ${game.player2_bot_id}`
  const winnerName = game.winner_bot_id ? names[game.winner_bot_id] ?? null : null

  const effectiveStep =
    step === null ? game.moves.length : Math.min(step, game.moves.length)
  const visibleMoves = game.moves.slice(0, effectiveStep)
  const currentMove = effectiveStep > 0 ? game.moves[effectiveStep - 1] : null
  const currentPlayerName =
    currentMove?.player === 1 ? player1Name : currentMove?.player === 2 ? player2Name : null

  return (
    <article className="panel game-card">
      <div className="game-card-head">
        <div>
          <p className="eyebrow">Partida {game.game_number}</p>
          <h2>
            {game.status === 'finished' && winnerName
              ? `${winnerName} gana`
              : game.status === 'finished'
                ? 'Partida terminada'
                : `Jugada ${game.moves.length}`}
          </h2>
        </div>
        <StatusPill status={game.status} pulse />
      </div>

      <div className="game-players">
        <div className="game-player">
          <span className="dot p1" />
          <div>
            <strong>{player1Name}</strong>
            <em>Jugador 1 · izquierda ↔ derecha</em>
          </div>
        </div>
        <div className="game-player right">
          <span className="dot p2" />
          <div>
            <strong>{player2Name}</strong>
            <em>Jugador 2 · arriba ↕ abajo</em>
          </div>
        </div>
      </div>

      <div className="board-wrap">
        <HexBoard
          size={match.board_size}
          moves={visibleMoves}
          player1Name={player1Name}
          player2Name={player2Name}
        />
        {game.status === 'pending' && (
          <div className="board-overlay">Esperando a que empiece…</div>
        )}
      </div>

      {game.moves.length > 0 && (
        <div className="replay">
          <div className="replay-controls">
            <button
              className="btn btn-ghost btn-small"
              type="button"
              onClick={() => setStep(0)}
              disabled={effectiveStep === 0}
            >
              Inicio
            </button>
            <button
              className="btn btn-ghost btn-small"
              type="button"
              onClick={() => setStep(Math.max(0, effectiveStep - 1))}
              disabled={effectiveStep === 0}
            >
              −1
            </button>
            <span className="replay-count mono">
              {effectiveStep} / {game.moves.length}
            </span>
            <button
              className="btn btn-ghost btn-small"
              type="button"
              onClick={() => setStep(Math.min(game.moves.length, effectiveStep + 1))}
              disabled={effectiveStep === game.moves.length}
            >
              +1
            </button>
            <button
              className="btn btn-ghost btn-small"
              type="button"
              onClick={() => setStep(null)}
              disabled={step === null}
            >
              Seguir
            </button>
          </div>
          <input
            className="replay-slider"
            type="range"
            min={0}
            max={game.moves.length}
            value={effectiveStep}
            onChange={(event) => setStep(Number(event.target.value))}
            aria-label={`Jugada visible de la partida ${game.game_number}`}
          />
          <div className="moves-strip" role="group" aria-label="Jugadas">
            {game.moves.map((move, index) => {
              const isActive = effectiveStep === index + 1
              return (
                <button
                  key={`${move.number}-${move.row}-${move.col}`}
                  type="button"
                  className={`move-chip ${move.player === 1 ? 'p1' : 'p2'} ${
                    isActive ? 'active' : ''
                  }`}
                  onClick={() => setStep(index + 1)}
                  aria-label={`Ir a la jugada ${move.number}: ${move.player === 1 ? player1Name : player2Name} en fila ${move.row + 1}, columna ${move.col + 1}`}
                >
                  <span>{move.number}</span>
                  <small>
                    {move.row + 1},{move.col + 1}
                  </small>
                </button>
              )
            })}
          </div>
          {currentMove && (
            <p className="move-caption">
              Jugada {currentMove.number}: <strong>{currentPlayerName}</strong> en
              fila {currentMove.row + 1}, columna {currentMove.col + 1} ·{' '}
              {currentMove.elapsed_ms} ms
            </p>
          )}
        </div>
      )}

      {game.status === 'finished' && (
        <div className={`game-result ${game.winner_bot_id ? 'ok' : 'bad'}`}>
          <div className="game-result-head">
            <span>{winnerName ? `Ganador: ${winnerName}` : 'Sin ganador'}</span>
            <span className="reason-chip">{reasonLabel(game.end_reason)}</span>
          </div>
          {game.detail && <p>{game.detail}</p>}
        </div>
      )}
      {game.status === 'failed' && (
        <div className="game-result bad">
          <div className="game-result-head">
            <span>Partida fallida</span>
            <span className="reason-chip">{reasonLabel(game.end_reason)}</span>
          </div>
          {game.detail && <p>{game.detail}</p>}
        </div>
      )}
    </article>
  )
}

export function MatchPage({ matchId, onBack }: MatchPageProps) {
  const [match, setMatch] = useState<Match | null>(null)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    let timer: number | undefined

    async function load() {
      try {
        const data = await fetchMatch(matchId)
        if (cancelled) {
          return
        }
        setMatch(data)
        setError('')
        if (data.status === 'queued' || data.status === 'running') {
          timer = window.setTimeout(() => void load(), 1200)
        }
      } catch (cause) {
        if (!cancelled) {
          setError(cause instanceof Error ? cause.message : 'No se pudo cargar el reto.')
        }
      }
    }

    setMatch(null)
    void load()
    return () => {
      cancelled = true
      if (timer !== undefined) {
        window.clearTimeout(timer)
      }
    }
  }, [matchId, refreshKey])

  const live = match?.status === 'queued' || match?.status === 'running'
  const winnerName =
    match && match.winner_bot_id
      ? match.winner_bot_id === match.bot1.id
        ? match.bot1.name
        : match.bot2.name
      : null

  return (
    <section className="page">
      <button className="btn btn-ghost back-btn" type="button" onClick={onBack}>
        ← Retos
      </button>

      {error && (
        <div className="alert alert-error">
          {error}
          <button
            className="btn btn-small"
            type="button"
            onClick={() => setRefreshKey((value) => value + 1)}
          >
            Reintentar
          </button>
        </div>
      )}

      {match === null && !error ? (
        <div className="panel loading-panel">Cargando reto #{matchId}…</div>
      ) : match ? (
        <>
          <header className="match-head">
            <div>
              <p className="eyebrow">Reto #{match.id}</p>
              <h1>
                {match.bot1.name} <span className="versus-inline">vs</span>{' '}
                {match.bot2.name}
              </h1>
              <p className="lede">
                {match.board_size}×{match.board_size} ·{' '}
                {formatSeconds(match.time_limit_ms)} por jugada ·{' '}
                {formatDate(match.created_at)}
                {live && <span className="live-note"> · actualizando en vivo</span>}
              </p>
            </div>
            <div className="match-head-status" aria-live="polite">
              <StatusPill status={match.status} pulse />
              <span className="score-big">
                {match.score_bot1} – {match.score_bot2}
              </span>
            </div>
          </header>

          <div className="match-bots">
            <div className="match-bot">
              <span className="bot-letter">A</span>
              <div>
                <strong>{match.bot1.name}</strong>
                <span>{formatRating(match.bot1.rating)} Elo</span>
              </div>
            </div>
            <span className="match-vs">VS</span>
            <div className="match-bot right">
              <span className="bot-letter">B</span>
              <div>
                <strong>{match.bot2.name}</strong>
                <span>{formatRating(match.bot2.rating)} Elo</span>
              </div>
            </div>
          </div>

          {match.status === 'finished' && (
            <div className={`result-banner ${winnerName ? 'ok' : 'draw'}`}>
              <strong>
                {winnerName
                  ? `Ganador del reto: ${winnerName}`
                  : 'El reto terminó empatado'}
              </strong>
              {match.detail && <p>{match.detail}</p>}
            </div>
          )}
          {match.status === 'failed' && (
            <div className="result-banner bad">
              <strong>El reto no se pudo completar</strong>
              {match.detail && <p>{match.detail}</p>}
            </div>
          )}
          {match.status === 'queued' && (
            <div className="result-banner waiting">
              <strong>El reto está en cola</strong>
              <p>
                Se juega en cuanto el worker quede libre. La página se actualiza
                sola.
              </p>
            </div>
          )}

          <div className="games-grid">
            {match.games.map((game) => (
              <GameCard key={game.id} game={game} match={match} />
            ))}
          </div>
        </>
      ) : null}
    </section>
  )
}
