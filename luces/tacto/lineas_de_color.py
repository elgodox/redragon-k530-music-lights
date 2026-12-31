from utiles import *

NOMBRE = "Líneas de color"
DESCRIPCION = "Cada fila tiene su color: al tocar una tecla se prende la línea entera, y la tecla queda en blanco."


class Modo(Tacto):
    DURA = 0.9

    def pintar(self, teclas):
        filas, blancas = [NEGRO] * 5, {}
        for q in self.toques:
            luz = 1.0 if q.suelta is None else limitar(1 - (self.t - q.suelta) / self.DURA) ** 1.5
            tono = (0.0, 0.09, 0.33, 0.55, 0.8)[q.fila] if self.ajustes["tacto_varios"] else self.ajustes["tacto_tono"] / 255 + q.fila * 0.03
            filas[q.fila] = brillar(filas[q.fila], hsv(tono, 1, luz * 0.85))
            blancas[q.nombre] = max(luz, blancas.get(q.nombre, 0))
        return [mezclar(filas[k.fila], (1, 1, 1), blancas.get(k.nombre, 0)) for k in teclas]
