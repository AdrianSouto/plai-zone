import { useCallback, useEffect, useState } from 'react'
import { fetchBots } from './api'
import { BotsPage } from './components/BotsPage'
import { ChallengePage } from './components/ChallengePage'
import { LeaderboardPage } from './components/LeaderboardPage'
import { MatchPage } from './components/MatchPage'
import FaceToFace, { type FaceToFaceRoute } from './faceToFace/FaceToFace'
import type { Bot } from './types'
import './App.css'

type Route =
  | { view: 'ranking' }
  | { view: 'bots' }
  | { view: 'challenge' }
  | { view: 'match'; matchId: number }
  | { view: FaceToFaceRoute }

function isPlayView(view: Route['view']): view is FaceToFaceRoute {
  return view === 'play' || view === 'playRules' || view === 'playSettings'
}

function parseRoute(): Route {
  const raw = window.location.hash.replace(/^#\/?/, '')
  const [section, value] = raw.split('/')

  if (section === 'jugar') {
    if (value === 'reglas') {
      return { view: 'playRules' }
    }
    if (value === 'ajustes') {
      return { view: 'playSettings' }
    }
    return { view: 'play' }
  }
  if (section === 'bots') {
    return { view: 'bots' }
  }
  if (section === 'challenge') {
    return { view: 'challenge' }
  }
  if (section === 'matches' && value) {
    const matchId = Number(value)
    if (Number.isInteger(matchId) && matchId > 0) {
      return { view: 'match', matchId }
    }
  }
  return { view: 'ranking' }
}

function App() {
  const [route, setRoute] = useState<Route>(parseRoute)
  const [bots, setBots] = useState<Bot[]>([])
  const [botsLoading, setBotsLoading] = useState(true)
  const [botsError, setBotsError] = useState('')
  const [boardSize, setBoardSize] = useState(8)

  const loadBots = useCallback(async () => {
    setBotsError('')
    try {
      setBots(await fetchBots())
    } catch (cause) {
      setBotsError(cause instanceof Error ? cause.message : 'No se pudieron cargar los bots.')
    } finally {
      setBotsLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadBots()
  }, [loadBots])

  useEffect(() => {
    const onHashChange = () => setRoute(parseRoute())
    window.addEventListener('hashchange', onHashChange)
    if (!window.location.hash) {
      window.location.hash = '#/ranking'
    }
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  const activeSection =
    route.view === 'match'
      ? 'challenge'
      : isPlayView(route.view)
        ? 'play'
        : route.view

  const topbar = (
    <header className="topbar">
      <div className="topbar-inner">
        <a className="brand" href="#/ranking" aria-label="Hex Arena, ir al ranking">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 48 48">
              <defs>
                <linearGradient id="brand-gradient" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#8af5cb" />
                  <stop offset="100%" stopColor="#38bdf8" />
                </linearGradient>
              </defs>
              <polygon
                points="24,2.5 43,13.5 43,34.5 24,45.5 5,34.5 5,13.5"
                fill="url(#brand-gradient)"
              />
              <polygon
                points="24,12 34,18 34,30 24,36 14,30 14,18"
                fill="#070b10"
                opacity="0.82"
              />
              <circle cx="24" cy="24" r="4.4" fill="#6ee7b7" />
            </svg>
          </span>
          <span className="brand-text">
            <strong>Hex Arena</strong>
            <small>liga de bots</small>
          </span>
        </a>
        <nav className="nav" aria-label="Secciones">
          <a className={activeSection === 'ranking' ? 'active' : ''} href="#/ranking">
            Ranking
          </a>
          <a className={activeSection === 'bots' ? 'active' : ''} href="#/bots">
            Bots
          </a>
          <a className={activeSection === 'challenge' ? 'active' : ''} href="#/challenge">
            Retos
          </a>
          <a className={activeSection === 'play' ? 'active' : ''} href="#/jugar">
            Jugar
          </a>
        </nav>
      </div>
    </header>
  )

  if (isPlayView(route.view)) {
    return (
      <div className="face-to-face bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        {topbar}
        <div className="face-to-face-body">
          <FaceToFace
            route={route.view}
            boardSize={boardSize}
            onBoardSizeChange={setBoardSize}
            onNavigate={(hash) => {
              window.location.hash = hash
            }}
          />
        </div>
      </div>
    )
  }

  return (
    <div className="arena-app">
      {topbar}

      <div className="arena-scroll">
        <div className="app-shell">
          <main>
            {botsError && (
              <div className="alert alert-error global-alert">
                <span>{botsError}</span>
                <button className="btn btn-small" type="button" onClick={() => void loadBots()}>
                  Reintentar
                </button>
              </div>
            )}

            {route.view === 'ranking' && <LeaderboardPage />}
            {route.view === 'bots' && (
              <BotsPage bots={bots} loading={botsLoading} onChanged={loadBots} />
            )}
            {route.view === 'challenge' && (
              <ChallengePage
                bots={bots}
                onCreated={(matchId) => {
                  window.location.hash = `#/matches/${matchId}`
                }}
                onOpenMatch={(matchId) => {
                  window.location.hash = `#/matches/${matchId}`
                }}
              />
            )}
            {route.view === 'match' && (
              <MatchPage
                matchId={route.matchId}
                onBack={() => {
                  window.location.hash = '#/challenge'
                }}
              />
            )}
          </main>

          <footer className="app-footer">
            <span>Hex 7×7 configurable · 30 s por jugada · bots aislados en procesos.</span>
            <span className="mono">PlayerAdrIAn es el bot de la casa.</span>
          </footer>
        </div>
      </div>
    </div>
  )
}

export default App
