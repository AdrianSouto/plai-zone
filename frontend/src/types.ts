export interface Bot {
  id: number
  name: string
  version: number
  status: string
  is_house: boolean
  rating: number
  wins: number
  losses: number
  games: number
  created_at: string
  updated_at: string
}

export interface BotCreated {
  bot: Bot
  token: string
}

export interface BotRef {
  id: number
  name: string
  version: number
  is_house: boolean
  rating: number
}

export interface LeaderboardEntry {
  rank: number
  bot_id: number
  name: string
  rating: number
  wins: number
  losses: number
  games: number
  win_rate: number
  is_house: boolean
}

export interface Move {
  number: number
  player: number
  bot_id: number
  row: number
  col: number
  elapsed_ms: number
}

export type MatchStatus = 'queued' | 'running' | 'finished' | 'failed'
export type GameStatus = 'pending' | 'running' | 'finished' | 'failed'

export interface Game {
  id: number
  game_number: number
  status: GameStatus
  player1_bot_id: number
  player2_bot_id: number
  winner_bot_id: number | null
  winner_player: number | null
  end_reason: string | null
  detail: string | null
  moves: Move[]
  started_at: string | null
  finished_at: string | null
}

export interface Match {
  id: number
  status: MatchStatus
  board_size: number
  time_limit_ms: number
  bot1: BotRef
  bot2: BotRef
  winner_bot_id: number | null
  score_bot1: number
  score_bot2: number
  end_reason: string | null
  detail: string | null
  created_at: string
  started_at: string | null
  finished_at: string | null
  games: Game[]
}

export interface MatchSummary {
  id: number
  status: MatchStatus
  board_size: number
  time_limit_ms: number
  bot1: BotRef
  bot2: BotRef
  winner_bot_id: number | null
  score_bot1: number
  score_bot2: number
  end_reason: string | null
  created_at: string
  started_at: string | null
  finished_at: string | null
}

export interface CreateMatchInput {
  bot1_id: number
  bot2_id: number
  board_size: number
  time_limit_ms: number
}
