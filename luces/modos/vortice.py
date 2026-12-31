from math import atan2, hypot, pi

from utiles import *

NOMBRE = "Vórtice"
GRUPO = "musica"
DESCRIPCION = "Un remolino que gira más rápido cuanto más fuerte suena y se sacude con los graves."


class Modo:
    def __init__(self):
        self.fase, self.previo = 0.0, 0.0

    def cuadro(self, t, teclas, audio):
        dt, self.previo = limitar(t - self.previo, 0, 0.1), t
        self.fase += dt * (0.12 + audio.energia * 0.9 + audio.golpe * 1.3)
        sal = []
        for k in teclas:
            x, y = (k.x - 0.5) * 15 * 0.42, k.fila - 2
            r, a = hypot(x, y), atan2(y, x) / (2 * pi)
            brazo = (a * 2 + r * 0.22 - self.fase * 1.5) % 1
            luz = (1 - abs(brazo * 2 - 1)) ** 1.6
            sal.append(hsv(a + r * 0.08 - self.fase * 0.4, 1 - audio.golpe * max(0, 1 - r) * 0.8, luz * (0.35 + 0.65 * max(audio.energia, audio.golpe))))
        return sal
