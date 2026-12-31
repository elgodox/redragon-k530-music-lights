import random

from utiles import *

NOMBRE = "Tormenta"
GRUPO = "musica"
DESCRIPCION = "Llueve al ritmo de los agudos y cada golpe fuerte descarga un rayo."


class Modo:
    def __init__(self):
        self.gotas, self.previo, self.golpes, self.rayo, self.t_rayo, self.fuerza = [], 0.0, None, [], -9.0, 0.0

    def cuadro(self, t, teclas, audio):
        dt, self.previo = limitar(t - self.previo, 0, 0.1), t
        if random.random() < dt * (5 + 45 * audio.agudos + 20 * audio.medios):
            self.gotas.append([random.uniform(0, 15), -0.5, random.uniform(7, 11)])
        for g in self.gotas:
            g[1] += g[2] * dt
        self.gotas = [g for g in self.gotas if g[1] < 6]
        if self.golpes not in (None, audio.golpes) and t - self.t_rayo > 0.28:
            x, self.rayo = random.uniform(2, 13), []
            for _ in range(5):
                self.rayo.append(x)
                x += random.choice((-1.1, -0.5, 0.5, 1.1))
            self.t_rayo, self.fuerza = t, 0.5 + 0.5 * audio.golpe
        self.golpes = audio.golpes
        edad = t - self.t_rayo
        destello = self.fuerza * max(0, 1 - edad / 0.35) * (0.55 if 0.05 < edad < 0.09 else 1)
        sal = []
        for k in teclas:
            x, c = k.x * 15, (0, 0.01, 0.05)
            for gx, gy, _ in self.gotas:
                if abs(gx - x) < max(0.6, k.rect[2] / 2):
                    cola = gy - k.fila
                    c = brillar(c, escalar((0.05, 0.35, 1), limitar(1 - cola / 1.6) if cola >= 0 else limitar(1 + cola * 2)))
            if destello > 0:
                c = brillar(c, escalar((0.35, 0.35, 0.6), destello * 0.45))
                if abs(self.rayo[k.fila] - x) < max(0.7, k.rect[2] / 2):
                    c = brillar(c, escalar((1, 1, 1), destello))
            sal.append(c)
        return sal
