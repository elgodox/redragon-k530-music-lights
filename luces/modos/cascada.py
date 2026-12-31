from collections import deque

from utiles import *

NOMBRE = "Cascada"
GRUPO = "musica"
DESCRIPCION = "El sonido entra por abajo y sube: cada fila muestra lo que sonó un instante antes."
CALOR = [(0, 0, 0), (0.10, 0, 0.45), (0.75, 0, 0.55), (1, 0.25, 0), (1, 0.85, 0.1), (1, 1, 0.9)]


class Modo:
    PASO = 0.085

    def __init__(self):
        self.filas, self.ultimo = deque([[0.0] * 14] * 6, maxlen=6), 0.0

    def cuadro(self, t, teclas, audio):
        if t - self.ultimo >= self.PASO:
            self.ultimo = t
            self.filas.appendleft([float(b) for b in audio.bandas])
        f = limitar((t - self.ultimo) / self.PASO)
        sal = []
        for k in teclas:
            a = 4 - k.fila
            nueva, vieja = max(self.filas[a][k.b0:k.b1 + 1]), max(self.filas[a + 1][k.b0:k.b1 + 1])
            sal.append(rampa((vieja + (nueva - vieja) * f) ** 1.3 * (1 - a * 0.07), CALOR))
        return sal
