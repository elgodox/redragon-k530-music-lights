from math import exp

from utiles import *

NOMBRE = "Corriente"
DESCRIPCION = "Dos descargas salen de la tecla hacia los costados, corren por su línea y rebotan en los bordes."


class Modo(Tacto):
    DURA = 1.5

    def pintar(self, teclas):
        sal = []
        for k in teclas:
            x, c = k.x * 15, NEGRO
            for q in self.toques:
                edad = self.t - q.t
                if q.fila != k.fila or edad > self.DURA:
                    continue
                for rumbo in (-1, 1):
                    punta = (q.x + rumbo * edad * 17) % 30
                    punta, sentido = (punta, rumbo) if punta <= 15 else (30 - punta, -rumbo)
                    atras = (punta - x) * sentido
                    ancho = k.rect[2] / 2
                    luz = 1 if abs(atras) <= ancho else exp(-(atras - ancho) / 1.8) if atras > 0 else 0
                    luz *= 1 - edad / self.DURA
                    c = brillar(c, mezclar(hsv(q.tono, 1, luz), (luz, luz, luz), 0.7 if abs(atras) <= ancho else 0))
            sal.append(c)
        return sal
