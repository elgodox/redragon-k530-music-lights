import random
from math import cos, exp, pi, sin

from utiles import *

NOMBRE = "Salpicadura"
DESCRIPCION = "Cada toque revienta en gotitas de colores que saltan para todos lados."


class Modo(Tacto):
    def iniciar(self):
        self.gotas = []

    def al_tocar(self, q):
        for _ in range(11):
            a, v = random.uniform(0, 2 * pi), random.uniform(3, 10)
            tono = random.random() if self.ajustes["tacto_varios"] else q.tono + random.uniform(-0.05, 0.05)
            self.gotas.append([q.x, q.fila, cos(a) * v, sin(a) * v * 0.6, tono, self.t, random.uniform(0.5, 1.1)])
        self.gotas = self.gotas[-130:]

    def pintar(self, teclas):
        self.gotas = [g for g in self.gotas if self.t - g[5] < g[6]]
        for g in self.gotas:
            g[0], g[1] = g[0] + g[2] * self.dt, g[1] + g[3] * self.dt
            g[2], g[3] = g[2] * (1 - 2.2 * self.dt), g[3] * (1 - 2.2 * self.dt)
        vivas = [(x, y, hsv(tono, 1, (1 - (self.t - n) / dura) ** 0.7)) for x, y, _, _, tono, n, dura in self.gotas]
        sal = []
        for k in teclas:
            kx, c = k.x * 15, NEGRO
            for x, y, color in vivas:
                d = max(0, abs(kx - x) - k.rect[2] / 2 + 0.5) ** 2 + (k.fila - y) ** 2
                if d < 1.6:
                    c = brillar(c, escalar(color, exp(-d * 2.4)))
            sal.append(c)
        return sal
