from utiles import *

NOMBRE = "Negativo"
DESCRIPCION = "Al revés que los demás: el teclado está todo encendido y donde tocás se abre un agujero de oscuridad."
FONDO = False
SE_APAGA = "Onda final"


class Modo(Tacto):
    DURA = 1.3

    def pintar(self, teclas):
        sal = []
        for k in teclas:
            x, sombra = k.x * 15, 0.0
            for q in self.toques:
                edad = self.t - q.t
                d = ((x - q.x) ** 2 + ((k.fila - q.fila) * 1.15) ** 2) ** 0.5
                if edad < self.DURA:
                    sombra = max(sombra, limitar(1.3 - abs(d - edad * 8) / 1.2) * (1 - edad / self.DURA))
                if k.nombre == q.nombre and q.suelta is None:
                    sombra = 1.0
            tono = k.x * 0.8 + self.t * 0.04 if self.ajustes["tacto_varios"] else self.ajustes["tacto_tono"] / 255 + k.x * 0.08
            sal.append(hsv(tono, 1, 0.75 * (1 - sombra)))
        return sal
