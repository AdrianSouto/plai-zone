"""Bot de ejemplo: elige al azar una casilla libre."""

import random


class Player:
    def __init__(self, player_id):
        self.player_id = player_id  # 1 conecta izquierda con derecha, 2 arriba con abajo

    def play(self, board):
        libres = board.get_possible_moves()
        if not libres:
            return (0, 0)
        return random.choice(libres)
