import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { createPortal } from 'react-dom'
import { deleteBot, updateBot, uploadBot } from '../api'
import { formatDate, formatPercent, formatRating } from '../format'
import type { Bot, BotCreated } from '../types'

interface BotsPageProps {
  bots: Bot[]
  loading: boolean
  onChanged: () => Promise<void>
}

export function BotsPage({ bots, loading, onChanged }: BotsPageProps) {
  const [name, setName] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const [created, setCreated] = useState<BotCreated | null>(null)
  const [copied, setCopied] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [manageBot, setManageBot] = useState<Bot | null>(null)
  const [manageToken, setManageToken] = useState('')
  const [manageFile, setManageFile] = useState<File | null>(null)
  const [manageBusy, setManageBusy] = useState(false)
  const [manageError, setManageError] = useState('')
  const [manageMessage, setManageMessage] = useState('')
  const [confirmDelete, setConfirmDelete] = useState(false)
  const manageFileRef = useRef<HTMLInputElement>(null)

  const closeManage = () => {
    setManageBot(null)
    setManageToken('')
    setManageFile(null)
    setManageError('')
    setManageMessage('')
    setConfirmDelete(false)
  }

  useEffect(() => {
    if (!manageBot) {
      return
    }
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        closeManage()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = previousOverflow
    }
  }, [manageBot])

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setUploadError('')
    setCreated(null)
    if (!name.trim()) {
      setUploadError('Ponle un nombre al bot.')
      return
    }
    if (!file) {
      setUploadError('Selecciona un archivo .py.')
      return
    }
    setUploading(true)
    try {
      const result = await uploadBot(name.trim(), file)
      setCreated(result)
      setName('')
      setFile(null)
      if (fileInputRef.current) {
        fileInputRef.current.value = ''
      }
      await onChanged()
    } catch (cause) {
      setUploadError(cause instanceof Error ? cause.message : 'No se pudo subir el bot.')
    } finally {
      setUploading(false)
    }
  }

  async function copyToken() {
    if (!created) {
      return
    }
    try {
      await navigator.clipboard.writeText(created.token)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  async function handleUpdateVersion() {
    if (!manageBot) {
      return
    }
    setManageError('')
    setManageMessage('')
    if (!manageToken.trim()) {
      setManageError('Escribe el token de gestión del bot.')
      return
    }
    if (!manageFile) {
      setManageError('Selecciona el archivo .py de la nueva versión.')
      return
    }
    setManageBusy(true)
    try {
      const updated = await updateBot(manageBot.id, manageFile, manageToken.trim())
      setManageBot(updated)
      setManageFile(null)
      if (manageFileRef.current) {
        manageFileRef.current.value = ''
      }
      setManageMessage(`Versión ${updated.version} subida correctamente.`)
      await onChanged()
    } catch (cause) {
      setManageError(cause instanceof Error ? cause.message : 'No se pudo subir la versión.')
    } finally {
      setManageBusy(false)
    }
  }

  async function handleDelete() {
    if (!manageBot) {
      return
    }
    setManageError('')
    setManageMessage('')
    if (!manageToken.trim()) {
      setManageError('Escribe el token de gestión del bot.')
      return
    }
    if (!confirmDelete) {
      setConfirmDelete(true)
      return
    }
    setManageBusy(true)
    try {
      await deleteBot(manageBot.id, manageToken.trim())
      closeManage()
      await onChanged()
    } catch (cause) {
      setManageError(cause instanceof Error ? cause.message : 'No se pudo borrar el bot.')
    } finally {
      setManageBusy(false)
    }
  }

  return (
    <section className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Plantilla de la arena</p>
          <h1>Bots</h1>
          <p className="lede">
            Sube un único archivo .py con una clase <code>Player</code>. Cada
            jugada tiene un límite de 30 segundos y corre en un proceso aislado.
          </p>
        </div>
      </header>

      <div className="bots-layout">
        <div className="panel form-panel">
          <div className="panel-head">
            <h2>Subir un bot</h2>
            <span className="panel-hint">.py</span>
          </div>
          <form onSubmit={(event) => void handleUpload(event)} className="stack">
            <div className="field">
              <label htmlFor="bot-name">Nombre</label>
              <input
                id="bot-name"
                type="text"
                value={name}
                maxLength={60}
                placeholder="Mi bot"
                onChange={(event) => setName(event.target.value)}
                autoComplete="off"
              />
            </div>
            <div className="field">
              <label htmlFor="bot-file">Archivo</label>
              <input
                id="bot-file"
                ref={fileInputRef}
                type="file"
                accept=".py,text/x-python"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              />
            </div>
            {uploadError && <div className="alert alert-error">{uploadError}</div>}
            <button className="btn btn-primary" type="submit" disabled={uploading}>
              {uploading ? 'Validando y subiendo…' : 'Subir bot'}
            </button>
            <p className="form-note">
              Al subirlo recibirás un token secreto. Guárdalo: solo se muestra una vez.
            </p>
          </form>
        </div>

        <div className="panel contract-panel">
          <div className="panel-head">
            <h2>Contrato</h2>
            <span className="panel-hint">Python</span>
          </div>
          <pre className="code-block">
            <code>{`class Player:
    def __init__(self, player_id: int):
        ...

    def play(self, board) -> tuple:
        # (fila, columna)
        return (0, 0)`}</code>
          </pre>
          <ul className="contract-list">
            <li>
              <span className="dot p1" /> Jugador 1 conecta izquierda ↔ derecha.
            </li>
            <li>
              <span className="dot p2" /> Jugador 2 conecta arriba ↕ abajo.
            </li>
            <li>El tablero llega como una copia; alterarlo te descalifica.</li>
            <li>Jugada inválida, excepción o timeout: derrota automática.</li>
          </ul>
        </div>
      </div>

      {created && (
        <div className="panel token-panel" role="status">
          <div className="panel-head">
            <h2>Token de {created.bot.name}</h2>
            <button
              className="btn btn-ghost"
              type="button"
              onClick={() => setCreated(null)}
            >
              Cerrar
            </button>
          </div>
          <p>
            Guárdalo ahora. No se vuelve a mostrar y lo necesitas para subir una
            versión nueva o borrar el bot.
          </p>
          <div className="token-row">
            <code className="token-value">{created.token}</code>
            <button className="btn" type="button" onClick={() => void copyToken()}>
              {copied ? 'Copiado' : 'Copiar'}
            </button>
          </div>
        </div>
      )}

      <div className="panel roster-panel">
        <div className="panel-head">
          <h2>Bots activos</h2>
          <span className="panel-hint">{bots.length}</span>
        </div>
        {loading && bots.length === 0 ? (
          <div className="loading-panel">Cargando bots…</div>
        ) : bots.length === 0 ? (
          <div className="empty-panel compact">
            <h2>Sin bots todavía</h2>
            <p>El primer .py que subas abre la arena.</p>
          </div>
        ) : (
          <div className="bot-grid">
            {bots.map((bot) => {
              const winRate = bot.games ? bot.wins / bot.games : 0
              return (
                <article key={bot.id} className="bot-card">
                  <div className="bot-card-head">
                    <div>
                      <h3>
                        {bot.name}
                        {bot.is_house && <span className="tag">casa</span>}
                      </h3>
                      <p className="bot-meta">
                        v{bot.version} · desde {formatDate(bot.created_at)}
                      </p>
                    </div>
                    <span className="bot-rating">{formatRating(bot.rating)}</span>
                  </div>
                  <div className="bot-record">
                    <span>
                      <strong>{bot.wins}</strong> victorias
                    </span>
                    <span>
                      <strong>{bot.losses}</strong> derrotas
                    </span>
                    <span>
                      <strong>{bot.games}</strong> partidas
                    </span>
                  </div>
                  <div className="win-rate">
                    <span className="win-rate-track">
                      <span
                        className="win-rate-fill"
                        style={{ width: `${Math.round(winRate * 100)}%` }}
                      />
                    </span>
                    <span className="mono">
                      {bot.games ? formatPercent(winRate) : '—'}
                    </span>
                  </div>
                  <div className="bot-card-foot">
                    {bot.is_house ? (
                      <span className="panel-hint">Bot de la casa</span>
                    ) : (
                      <button
                        className="btn btn-ghost"
                        type="button"
                        onClick={() => {
                          setManageBot(bot)
                          setManageToken('')
                          setManageFile(null)
                          setManageError('')
                          setManageMessage('')
                          setConfirmDelete(false)
                        }}
                      >
                        Gestionar
                      </button>
                    )}
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </div>

      {manageBot &&
        createPortal(
          <div
            className="modal-backdrop"
            role="presentation"
            onMouseDown={(event) => {
              if (event.target === event.currentTarget) {
                closeManage()
              }
            }}
          >
          <div className="modal" role="dialog" aria-modal="true" aria-labelledby="manage-title">
            <div className="panel-head">
              <h2 id="manage-title">Gestionar {manageBot.name}</h2>
              <button className="btn btn-ghost" type="button" onClick={closeManage}>
                Cerrar
              </button>
            </div>
            <p className="modal-sub">
              Versión actual: v{manageBot.version}. Necesitas el token que recibiste
              al subir el bot.
            </p>
            <div className="field">
              <label htmlFor="manage-token">Token de gestión</label>
              <input
                id="manage-token"
                type="text"
                value={manageToken}
                onChange={(event) => {
                  setManageToken(event.target.value)
                  setConfirmDelete(false)
                }}
                placeholder="Pega el token"
                autoComplete="off"
                spellCheck={false}
                autoFocus
              />
            </div>

            <div className="modal-section">
              <h3>Subir una versión nueva</h3>
              <div className="inline-row">
                <input
                  ref={manageFileRef}
                  type="file"
                  accept=".py,text/x-python"
                  onChange={(event) => setManageFile(event.target.files?.[0] ?? null)}
                />
                <button
                  className="btn btn-primary"
                  type="button"
                  disabled={manageBusy}
                  onClick={() => void handleUpdateVersion()}
                >
                  {manageBusy ? 'Subiendo…' : 'Subir versión'}
                </button>
              </div>
            </div>

            <div className="modal-section danger-section">
              <h3>Borrar el bot</h3>
              <p>El bot sale del ranking y su archivo se elimina del servidor.</p>
              <button
                className="btn btn-danger"
                type="button"
                disabled={manageBusy}
                onClick={() => void handleDelete()}
              >
                {confirmDelete ? 'Sí, borrar definitivamente' : 'Borrar bot'}
              </button>
              {confirmDelete && (
                <button
                  className="btn btn-ghost"
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                >
                  Cancelar
                </button>
              )}
            </div>

            {manageError && <div className="alert alert-error">{manageError}</div>}
            {manageMessage && <div className="alert alert-ok">{manageMessage}</div>}
          </div>
        </div>,
          document.body,
        )}
    </section>
  )
}
