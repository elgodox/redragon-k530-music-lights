from utiles import *

NOMBRE = "Constelación"
DESCRIPCION = "Una línea de luz une cada tecla con la anterior. Mantené varias apretadas y quedan todas conectadas entre sí."


def _al_tramo(px, py, a, b):
    """Distancia de un punto al tramo que une dos toques, y en qué parte del tramo cae."""
    dx, dy = b.x - a.x, (b.fila - a.fila)
    largo = dx * dx + dy * dy
    p = limitar(((px - a.x) * dx + (py - a.fila) * dy) / largo) if largo else 0.0
    return ((px - a.x - dx * p) ** 2 + (py - a.fila - dy * p) ** 2) ** 0.5, p


class Modo(Tacto):
    DURA = 1.4

    def pintar(self, teclas):
        lineas = []
        for a, b in zip(self.toques, self.toques[1:]):
            if b.t - a.t < 2.5:
                lineas.append((a, b, limitar(1 - (self.t - b.t) / self.DURA), limitar((self.t - b.t) / 0.12)))
        juntas = list(self.apretadas.values())
        lineas += [(a, b, 1.0, 1.0) for i, a in enumerate(juntas) for b in juntas[i + 1:]]
        estrellas = {}
        for q in self.toques:
            luz = 1.0 if q.suelta is None else limitar(1 - (self.t - q.suelta) / self.DURA)
            estrellas[q.nombre] = max(luz, estrellas.get(q.nombre, 0))
        sal = []
        for k in teclas:
            c, x = NEGRO, k.x * 15
            for a, b, luz, avance in lineas:
                d, p = _al_tramo(x, k.fila, a, b)
                if luz > 0 and p <= avance:
                    c = brillar(c, hsv(a.tono + ((b.tono - a.tono + 0.5) % 1 - 0.5) * p, 1, luz * limitar(1.35 - d / 0.6)))
            sal.append(mezclar(c, (1, 1, 1), estrellas.get(k.nombre, 0)))
        return sal
