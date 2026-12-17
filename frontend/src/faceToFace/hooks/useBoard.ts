import { useState } from "react";
import DisjointSet from "../classes/DisjointSet.ts";

export default function useBoard(boardSize: number = 8) {
    const size = boardSize;

    const empty_color = '#d8d8d8';

    const initialBoard = () =>
        Array(size)
            .fill(0)
            .map(() =>
                Array(size)
                    .fill(0)
                    .map(() => ({
                        color: empty_color,
                        content: '',
                        value: 0,
                    }))
            );

    const [board, setBoard] = useState(initialBoard());
    const [turn, setTurn] = useState({ id: 1 });
    const [disjoinSet, setDisjoinSet] = useState(new DisjointSet(size));

    const CheckBoard = (dj: DisjointSet, row: number, col: number): number | null => {
        const parent = dj.find(row, col);

        const parentRow = Math.floor(parent / dj.parent.length);
        const parentCol = parent % dj.parent.length;
        const directions = dj.directions[parentRow][parentCol];

        // Mismo criterio que la arena: jugador 1 izquierda-derecha,
        // jugador 2 arriba-abajo.
        if (turn.id === 1 && directions.includes('left') && directions.includes('right')) {
            return 1;
        } else if (turn.id === 2 && directions.includes('up') && directions.includes('down')) {
            return 2;
        } else {
            return null;
        }
    };

    const Merge = (row: number, col: number, dj: DisjointSet) => {
        const new_disjointSet = dj;

        for (const [dx, dy] of new_disjointSet.adjacents) {
            const newRow = row + dx;
            const newCol = col + dy;

            if (newRow >= 0 && newRow < size && newCol >= 0 && newCol < size) {
                if (board[row][col].color === board[newRow][newCol].color) {
                    new_disjointSet.union(row, col, newRow, newCol);
                }
            }
        }
        setDisjoinSet(new_disjointSet);
    };

    const reset = () => {
        setBoard(initialBoard());
        setTurn({ id: 1 });
        setDisjoinSet(new DisjointSet(size));
    };

    return {
        board,
        setBoard,
        turn,
        setTurn,
        Merge,
        CheckBoard,
        disjoinSet,
        empty_color,
        reset,
    };
}
