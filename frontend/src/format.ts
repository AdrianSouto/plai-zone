export const STATUS_LABELS: Record<string, string> = {
  queued: 'En cola',
  running: 'En juego',
  finished: 'Finalizado',
  failed: 'Fallido',
  pending: 'Pendiente',
}

export const REASON_LABELS: Record<string, string> = {
  connection: 'Conexión ganadora',
  timeout: 'Tiempo agotado',
  invalid_move: 'Jugada inválida',
  exception: 'Excepción',
  tampered: 'Tablero alterado',
  crash: 'Proceso caído',
  startup_failure: 'Error al iniciar',
  board_full: 'Tablero lleno',
  cancelled: 'Cancelada',
  interrupted: 'Interrumpida',
  finished: 'Reto terminado',
  draw: 'Empate',
  failed: 'Error interno',
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return '—'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return '—'
  }
  return new Intl.DateTimeFormat('es', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function formatSeconds(milliseconds: number): string {
  const seconds = milliseconds / 1000
  return Number.isInteger(seconds) ? `${seconds} s` : `${seconds.toFixed(1)} s`
}

export function formatRating(value: number): string {
  return value.toFixed(1)
}

export function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`
}

export function reasonLabel(reason: string | null): string {
  if (!reason) {
    return ''
  }
  return REASON_LABELS[reason] ?? reason
}
