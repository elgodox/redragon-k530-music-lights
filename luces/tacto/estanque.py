import numpy as np

from utiles import *

NOMBRE = "Estanque"
DESCRIPCION = "El teclado es agua: cada tecla es una gota, y las olas chocan entre sí y rebotan en los bordes."
SE_APAGA = "Desvanecer"


class Modo(Tacto):
    ANCHO, ALTO = 45, 15  # tres puntos de agua por tecla

    def iniciar(self):
        self.altura, self.impulso, self.resto = np.zeros((self.ALTO, self.ANCHO)), np.zeros((self.ALTO, self.ANCHO)), 0.0
        y, x = np.mgrid[0:self.ALTO, 0:self.ANCHO]
        self.y, self.x = y, x

    def al_tocar(self, q):
        gota = np.exp(-((self.x - q.x * 3 + 0.5) ** 2 + (self.y - q.fila * 3 - 1) ** 2) / 2.6)
        self.altura += 0.24 * gota  # se ve en el mismo instante en que se toca
        self.impulso += 9 * gota

    def pintar(self, teclas):
        self.resto += self.dt
        while self.resto > 0:  # pasos fijos y cortos, para que las olas no se descontrolen
            self.resto -= 0.0125
            b = np.pad(self.altura, 1, mode="edge")
            curva = b[:-2, 1:-1] + b[2:, 1:-1] + b[1:-1, :-2] + b[1:-1, 2:] - 4 * self.altura
            # El agua tira a quedar plana: sin eso, tipeando rápido se acumularía toda de un lado.
            self.impulso = (self.impulso + (curva * 420 - self.altura * 30) * 0.0125) * 0.982
            self.altura += self.impulso * 0.0125
        self.altura -= self.altura.mean()
        base = 0.56 if self.ajustes["tacto_varios"] else self.ajustes["tacto_tono"] / 255
        sal = []
        for k in teclas:
            x, y, w = k.rect
            a = float(self.altura[y * 3:y * 3 + 3, int(x * 3):max(int(x * 3) + 1, int((x + w) * 3))].mean()) * 5
            c = hsv(base + 0.06 - limitar(a) * 0.08, 1, limitar(0.10 + a * 0.9, 0.02, 1))
            sal.append(mezclar(c, (0.8, 1, 1), limitar(a - 0.75)))
        return sal
