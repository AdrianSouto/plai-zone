"""Bot de ejemplo: encadena piedras desde un lado hasta el otro.

El jugador 1 conecta izquierda con derecha y el jugador 2 arriba con abajo.
Empieza en el centro y en cada turno añade una piedra pegada a las suyas.
Primero busca una casilla que adelante su frente; si no puede, extiende la
cadena hacia atrás, hacia su lado de salida.
"""

VECINOS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, 1), (1, -1)]


class Player:
    def __init__(self, player_id):
        self.player_id = player_id  # 1 conecta izquierda con derecha, 2 arriba con abajo

    def play(self, board):
        size = board.size
        tablero = board.board
        centro = size // 2

        piedras = []
        libres = []
        for fila in range(size):
            for col in range(size):
                if tablero[fila][col] == self.player_id:
                    piedras.append((fila, col))
                elif tablero[fila][col] == 0:
                    libres.append((fila, col))

        if not libres:
            return (0, 0)

        if not piedras:
            # Primera jugada: el centro. Si está ocupado, cualquier casilla libre.
            if tablero[centro][centro] == 0:
                return (centro, centro)
            return libres[0]

        ejes = [self._eje(piedra) for piedra in piedras]
        frente = max(ejes)
        atras = min(ejes)

        mejor = None
        mejor_clave = None
        for fila, col in libres:
            if not self._toca_piedra_propia(tablero, size, fila, col):
                continue
            eje = self._eje((fila, col))
            if eje > frente:
                nivel = 0  # Avanza el frente.
            elif eje < atras:
                nivel = 1  # Extiende la cadena hacia el lado de salida.
            else:
                nivel = 2  # Rodea un bloqueo.
            # Entre casillas del mismo nivel, prefiere la más cercana a la línea central.
            desvio = abs(self._desvio(fila, col) - centro)
            clave = (nivel, desvio)
            if mejor_clave is None or clave < mejor_clave:
                mejor = (fila, col)
                mejor_clave = clave

        if mejor is None:
            # Ninguna casilla libre toca las piedras propias.
            return libres[0]
        return mejor

    def _eje(self, posicion):
        """Distancia recorrida en la dirección de la meta."""
        if self.player_id == 1:
            return posicion[1]  # Avanza por columnas.
        return posicion[0]  # Avanza por filas.

    def _desvio(self, fila, col):
        """Posición a lo ancho del camino."""
        if self.player_id == 1:
            return fila
        return col

    def _toca_piedra_propia(self, tablero, size, fila, col):
        for df, dc in VECINOS:
            nf, nc = fila + df, col + dc
            if 0 <= nf < size and 0 <= nc < size and tablero[nf][nc] == self.player_id:
                return True
        return False
