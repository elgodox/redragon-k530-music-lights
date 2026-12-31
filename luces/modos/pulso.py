from utiles import *

NOMBRE = "Pulso de graves"
GRUPO = "musica"
DESCRIPCION = "Con cada golpe de graves sale un anillo de luz desde el centro."


class Modo:
    def __init__(self):
        self.anillos, self.golpes = [], None

    def cuadro(self, t, teclas, audio):
        if self.golpes not in (None, audio.golpes):
            self.anillos.append((t, t * 0.13, 0.6 + 0.4 * audio.golpe))
        self.golpes = audio.golpes
        self.anillos = [a for a in self.anillos if t - a[0] < 0.9]
        sal = []
        for k in teclas:
            d, c = ((k.x - 0.5) ** 2 + ((k.y - 0.5) * 0.36) ** 2) ** 0.5, NEGRO
            for inicio, tono, fuerza in self.anillos:
                edad = t - inicio
                c = brillar(c, hsv(tono, 1, fuerza * max(0, 1 - abs(d - edad * 0.75) / 0.09) * (1 - edad / 0.9)))
            centro = max(0, 1 - d / 0.13) * audio.golpe
            sal.append(brillar(c, (centro, centro, centro)))
        return sal
