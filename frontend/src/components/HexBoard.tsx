import type { Move } from '../types'

interface HexBoardProps {
  size: number
  moves: Move[]
  player1Name: string
  player2Name: string
}

const RADIUS = 30
const SQRT3 = Math.sqrt(3)
const PADDING = 32

function hexPoints(cx: number, cy: number): string {
  return Array.from({ length: 6 }, (_, index) => {
    const angle = (Math.PI / 180) * (60 * index - 90)
    const x = cx + (RADIUS - 1.4) * Math.cos(angle)
    const y = cy + (RADIUS - 1.4) * Math.sin(angle)
    return `${x.toFixed(2)},${y.toFixed(2)}`
  }).join(' ')
}

export function HexBoard({ size, moves, player1Name, player2Name }: HexBoardProps) {
  const width = SQRT3 * RADIUS * (size + (size - 1) / 2) + PADDING * 2
  const height = 1.5 * RADIUS * (size - 1) + RADIUS * 2 + PADDING * 2

  const board = Array.from({ length: size }, () => Array<number>(size).fill(0))
  const numbers = Array.from({ length: size }, () =>
    Array<number | null>(size).fill(null),
  )

  for (const move of moves) {
    if (
      Number.isInteger(move.row) &&
      Number.isInteger(move.col) &&
      move.row >= 0 &&
      move.row < size &&
      move.col >= 0 &&
      move.col < size
    ) {
      board[move.row][move.col] = move.player
      numbers[move.row][move.col] = move.number
    }
  }

  const lastMove = moves.length > 0 ? moves[moves.length - 1] : null
  const center = (row: number, col: number) => ({
    x: PADDING + SQRT3 * RADIUS * (col + row / 2),
    y: PADDING + RADIUS + 1.5 * RADIUS * row,
  })

  return (
    <svg
      className="hex-board"
      viewBox={`0 0 ${width.toFixed(2)} ${height.toFixed(2)}`}
      role="img"
      aria-label={`Tablero de ${size} por ${size} con ${moves.length} jugadas.`}
    >
      <line
        className="hex-edge-p1"
        x1={3}
        y1={PADDING}
        x2={3}
        y2={height - PADDING}
      />
      <line
        className="hex-edge-p1"
        x1={width - 3}
        y1={PADDING}
        x2={width - 3}
        y2={height - PADDING}
      />
      <line
        className="hex-edge-p2"
        x1={PADDING}
        y1={3}
        x2={width - PADDING}
        y2={3}
      />
      <line
        className="hex-edge-p2"
        x1={PADDING}
        y1={height - 3}
        x2={width - PADDING}
        y2={height - 3}
      />

      {Array.from({ length: size }, (_, row) =>
        Array.from({ length: size }, (_, col) => {
          const { x, y } = center(row, col)
          const player = board[row][col]
          const isLast =
            lastMove !== null && lastMove.row === row && lastMove.col === col
          const owner =
            player === 1 ? player1Name : player === 2 ? player2Name : 'vacía'
          const className = [
            'hex-cell',
            player === 1 ? 'hex-p1' : player === 2 ? 'hex-p2' : 'hex-empty',
            isLast ? 'hex-last' : '',
          ]
            .filter(Boolean)
            .join(' ')

          return (
            <g key={`${row}-${col}`}>
              <polygon
                className={className}
                points={hexPoints(x, y)}
                data-row={row}
                data-col={col}
              >
                <title>
                  Fila {row + 1}, columna {col + 1}: {owner}
                </title>
              </polygon>
              {numbers[row][col] !== null && (
                <text className="hex-number" x={x} y={y + 0.5}>
                  {numbers[row][col]}
                </text>
              )}
            </g>
          )
        }),
      )}
    </svg>
  )
}
