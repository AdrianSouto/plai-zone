import { STATUS_LABELS } from '../format'

interface StatusPillProps {
  status: string
  pulse?: boolean
}

export function StatusPill({ status, pulse = false }: StatusPillProps) {
  const label = STATUS_LABELS[status] ?? status
  return (
    <span className={`status-pill status-${status}`}>
      <span className={pulse && status === 'running' ? 'status-dot pulse' : 'status-dot'} />
      {label}
    </span>
  )
}
