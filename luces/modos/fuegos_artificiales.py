import random
from math import cos, exp, pi, sin

from utiles import *

NOMBRE = "Fuegos artificiales"
GRUPO = "musica"
DESCRIPCION = "Cada golpe lanza una explosión de color y los platillos hacen brillar chispas."


class Modo:
    def __init__(self):
        self.chispas, self.golpes, self.platillos, self.brillos, self.previo, self.ultima = [], None, 0, {}, 0.0, 0.0

    def explotar(self, t, fuerza):
        x, y, tono, n = random.uniform(1.5, 13.5), random.uniform(0.3, 2.6), random.random(), 12
        for i in range(n):
            a, v = 2 * pi * i / n + random.uniform(-0.2, 0.2), random.uniform(3.0, 5.5) * fuerza
            self.chispas.append([x, y, cos(a) * v, sin(a) * v * 0.8, tono + random.uniform(-0.04, 0.04), t])
        self.ultima = t

    def cuadro(self, t, teclas, audio):
        dt, self.previo = limitar(t - self.previo, 0, 0.1), t
        if self.golpes not in (None, audio.golpes) or t - self.ultima > 2.5:
            self.explotar(t, 0.6 + 0.5 * audio.golpe)
        if audio.chispas != self.platillos:
            for i in random.sample(range(len(teclas)), 4):
                self.brillos[i] = t
        self.golpes, self.platillos = audio.golpes, audio.chispas
        self.chispas = [c for c in self.chispas if t - c[5] < 1.1][-90:]
        for c in self.chispas:
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[2] *= 1 - 1.6 * dt
            c[3] = c[3] * (1 - 1.6 * dt) + 2.5 * dt
        vivas = [(x, y, hsv(tono, limitar((t - n) * 5), 1), (1 - (t - n) / 1.1) ** 1.5) for x, y, _, _, tono, n in self.chispas]
        sal = []
        for i, k in enumerate(teclas):
            kx, ky, c = k.x * 15, k.fila, NEGRO
            for x, y, color, brillo in vivas:
                d = (kx - x) ** 2 + (ky - y) ** 2
                if d < 2.5:
                    c = brillar(c, escalar(color, brillo * exp(-d * 1.6)))
            b = max(0, 1 - (t - self.brillos.get(i, -9)) / 0.25) * 0.7
            sal.append(brillar(c, (b, b, b)))
        return sal
