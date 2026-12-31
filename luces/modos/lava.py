from math import sin

from utiles import *

NOMBRE = "Lámpara de lava"
DESCRIPCION = "Burbujas lentas que se juntan y se separan. Con música se agitan."


class Modo:
    def __init__(self):
        self.fase, self.previo = 0.0, 0.0

    def cuadro(self, t, teclas, audio):
        self.fase += limitar(t - self.previo, 0, 0.1) * (0.35 + audio.graves * 1.6)
        self.previo, f = t, self.fase
        bolas = [(7.5 + 6 * sin(f * a + i * 2.1), 2 + 2.3 * sin(f * b + i * 1.3), 1.5 + 0.4 * sin(f * 0.7 + i)) for i, (a, b) in enumerate(((0.61, 0.9), (0.47, 0.73), (0.83, 0.55), (0.35, 1.1)))]
        sal = []
        for k in teclas:
            x, y = k.x * 15, k.fila
            masa = sum(r * r / ((x - bx) ** 2 + ((y - by) * 1.3) ** 2 + 0.4) for bx, by, r in bolas)
            sal.append(rampa((masa - 0.45) / 2.2, [hsv(0.75 + t * 0.01, 1, 0.12), hsv(0.92 + t * 0.01, 1, 0.8), hsv(0.02 + t * 0.01, 1, 1), hsv(0.12 + t * 0.01, 0.7, 1)]))
        return sal
