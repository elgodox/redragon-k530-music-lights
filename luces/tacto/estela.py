from utiles import *

NOMBRE = "Estela"
DESCRIPCION = "Las teclas quedan encendidas por donde pasaron tus dedos y se apagan de a poco cambiando de color."


class Modo(Tacto):
    DURA = 3.2

    def pintar(self, teclas):
        ultimos = {q.nombre: q for q in self.toques}
        sal = []
        for k in teclas:
            q = ultimos.get(k.nombre)
            if q is None:
                sal.append(NEGRO)
            else:
                pasado = 0 if q.suelta is None else (self.t - q.suelta) / self.DURA
                sal.append(mezclar(hsv(q.tono + pasado * 0.35, 1, limitar(1 - pasado) ** 1.3), (1, 1, 1), limitar(0.7 - (self.t - q.t) * 4)))
        return sal
