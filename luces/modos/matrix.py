import random

from utiles import *

NOMBRE = "Código"
DESCRIPCION = "Lluvia de código verde cayendo por el teclado."


class Modo:
    def __init__(self):
        self.gotas, self.previo = [], 0.0

    def cuadro(self, t, teclas, audio):
        dt, self.previo = limitar(t - self.previo, 0, 0.1), t
        if random.random() < dt * (7 + 20 * audio.energia):
            self.gotas.append([random.randrange(-1, 14), -1.0, random.uniform(3.5, 8), random.uniform(2, 4)])
        for g in self.gotas:
            g[1] += g[2] * dt
        self.gotas = [g for g in self.gotas if g[1] - g[3] < 5]
        sal = []
        for k in teclas:
            c = NEGRO
            for col, y, _, cola in self.gotas:
                if k.b0 <= col <= k.b1:
                    d = y - k.fila
                    if -0.5 < d < 0.5:
                        c = brillar(c, (0.6, 1, 0.65))
                    elif 0.5 <= d < cola:
                        c = brillar(c, (0, 0.85 * (1 - d / cola) ** 1.4, 0.08))
            sal.append(c)
        return sal
