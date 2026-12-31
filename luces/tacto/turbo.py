from collections import deque
from math import sin

from utiles import *

NOMBRE = "Turbo"
DESCRIPCION = "Mide qué tan rápido escribís: el teclado se llena de izquierda a derecha, y al máximo se prende fuego."


class Modo(Tacto):
    DURA = 0.35
    MAXIMO = 9.0  # teclas por segundo con las que se llena

    def iniciar(self):
        self.horas, self.nivel, self.pico = deque(maxlen=60), 0.0, 0.0

    def al_tocar(self, toque):
        self.horas.append(self.t)

    def pintar(self, teclas):
        ritmo = sum(self.t - h < 2.5 for h in self.horas) / 2.5
        self.nivel += (limitar(ritmo / self.MAXIMO) - self.nivel) * min(1, self.dt * 3)
        self.pico = max(self.nivel, self.pico - self.dt * 0.12)
        fuego = limitar((self.nivel - 0.72) * 4)
        blancas = {q.nombre: 1 if q.suelta is None else limitar(1 - (self.t - q.suelta) / self.DURA) for q in self.toques}
        sal = []
        for k in teclas:
            x, _, w = k.rect
            color = rampa(k.x, [(0, 0.35, 1), (0, 1, 0.4), (1, 0.85, 0), (1, 0.05, 0)])
            llama = 0.6 + 0.4 * sin(k.x * 23 + self.t * 17) * sin(k.fila * 2.3 - self.t * 13)
            color = mezclar(color, (1, 0.12 + 0.5 * (k.fila / 4) * llama, 0), fuego)
            luz = limitar((self.nivel * 15 - x) / w) * (1 - fuego + fuego * llama)
            marca = 0.8 if self.pico > 0.03 and x <= self.pico * 15 < x + w else 0
            sal.append(mezclar(brillar(escalar(color, luz), (marca, marca, marca)), (1, 1, 1), blancas.get(k.nombre, 0) * 0.8))
        return sal

    def estado(self):
        return f"{round(self.nivel * self.MAXIMO * 60)} teclas por minuto"
