from utiles import *

NOMBRE = "Mira láser"
DESCRIPCION = "Dos rayos se abren desde la tecla, uno por su fila y otro por su columna, y forman una cruz."


class Modo(Tacto):
    DURA = 0.8

    def pintar(self, teclas):
        sal = []
        for k in teclas:
            x, ancho, c = k.x * 15, k.rect[2] / 2, NEGRO
            for q in self.toques:
                luz = 1.0 if q.suelta is None else limitar(1 - (self.t - q.suelta) / self.DURA) ** 1.4
                alcance = (self.t - q.t) * 32
                if k.nombre == q.nombre:
                    c = brillar(c, (luz, luz, luz))
                elif k.fila == q.fila and abs(x - q.x) < alcance:
                    c = brillar(c, hsv(q.tono, 1, luz * 0.9))
                elif abs(x - q.x) <= max(0.55, ancho) and abs(k.fila - q.fila) * 3 < alcance:
                    c = brillar(c, hsv(q.tono + 0.5 * self.ajustes["tacto_varios"], 1, luz * 0.9))
            sal.append(c)
        return sal
