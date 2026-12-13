import type {
  Bot,
  BotCreated,
  CreateMatchInput,
  LeaderboardEntry,
  Match,
  MatchSummary,
} from './types'

const API_BASE = (
  (import.meta.env.VITE_API_URL as string | undefined) ?? ''
).replace(/\/+$/, '')

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, options)

  if (!response.ok) {
    let detail = `Error ${response.status}`
    try {
      const body = (await response.json()) as { detail?: unknown }
      if (typeof body.detail === 'string') {
        detail = body.detail
      } else if (Array.isArray(body.detail)) {
        detail = body.detail
          .map((item) => {
            if (typeof item === 'object' && item !== null && 'msg' in item) {
              return String((item as { msg: unknown }).msg)
            }
            return String(item)
          })
          .join(', ')
      }
    } catch {
      // La respuesta no era JSON; se conserva el mensaje genérico.
    }
    throw new Error(detail)
  }

  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

export function fetchBots(): Promise<Bot[]> {
  return request<Bot[]>('/bots')
}

export function fetchLeaderboard(): Promise<LeaderboardEntry[]> {
  return request<LeaderboardEntry[]>('/leaderboard')
}

export function fetchMatches(limit = 20): Promise<MatchSummary[]> {
  return request<MatchSummary[]>(`/matches?limit=${limit}`)
}

export function fetchMatch(matchId: number): Promise<Match> {
  return request<Match>(`/matches/${matchId}`)
}

export function createMatch(input: CreateMatchInput): Promise<Match> {
  return request<Match>('/matches', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
}

export function uploadBot(name: string, file: File): Promise<BotCreated> {
  const form = new FormData()
  form.append('name', name)
  form.append('file', file)
  return request<BotCreated>('/bots', { method: 'POST', body: form })
}

export function updateBot(
  botId: number,
  file: File,
  token: string,
): Promise<Bot> {
  const form = new FormData()
  form.append('file', file)
  return request<Bot>(`/bots/${botId}`, {
    method: 'PUT',
    headers: { 'X-Bot-Token': token },
    body: form,
  })
}

export function deleteBot(botId: number, token: string): Promise<void> {
  return request<void>(`/bots/${botId}`, {
    method: 'DELETE',
    headers: { 'X-Bot-Token': token },
  })
}
