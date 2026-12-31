import random

from utiles import *

NOMBRE = "Pista de baile"
GRUPO = "musica"
DESCRIPCION = "Baldosas de colores que cambian de lugar en cada golpe, como un piso de discoteca."


class Modo:
    def __init__(self):
        self.golpes, self.tonos, self.salto = None, {}, 0.0

    def cuadro(self, t, teclas, audio):
        if self.golpes != audio.golpes or t - self.salto > 2 or not self.tonos:
            base = random.random()
            paleta = [base, base + 0.12, base + 0.5, base + 0.62]
            self.tonos = {(x, y): random.choice(paleta) for x in range(8) for y in range(3)}
            self.apagadas = set(random.sample(list(self.tonos), 7))
            self.golpes, self.salto = audio.golpes, t
        brillo = 0.22 + 0.25 * audio.energia + 0.6 * audio.golpe
        sal = []
        for k in teclas:
            baldosa = (min(7, int(k.x * 15 / 2)), k.fila // 2)
            sal.append(hsv(self.tonos[baldosa], 1, brillo * (0.12 if baldosa in self.apagadas else 1)))
        return sal
