import random

from utiles import *

NOMBRE = "Colonia viva"
GRUPO = "musica"
DESCRIPCION = "Células que nacen, crecen y mueren según sus vecinas. La música marca cada generación y siembra vida nueva."


class Modo:
    def __init__(self):
        self.edad, self.brillo, self.cerca, self.golpes, self.platillos, self.paso = {}, {}, None, 0, 0, 0.0

    def generacion(self):
        nueva = {}
        for n, v in self.cerca.items():
            vivas = sum(x in self.edad for x in v)
            if n in self.edad and vivas in (2, 3):
                nueva[n] = self.edad[n] + 1
            elif n not in self.edad and vivas == 2 and random.random() < 0.8:
                nueva[n] = 0
        self.edad = {n: e for n, e in nueva.items() if e < 9}

    def cuadro(self, t, teclas, audio):
        if self.cerca is None:
            self.cerca = vecinas(teclas)
        if audio.golpes != self.golpes or t - self.paso > 0.9:
            self.generacion()
            self.golpes, self.paso = audio.golpes, t
        if audio.chispas != self.platillos or len(self.edad) < 5:
            for n in random.sample(list(self.cerca), 6 if len(self.edad) < 5 else 1):
                self.edad.setdefault(n, 0)
        self.platillos = audio.chispas
        sal = []
        for k in teclas:
            e = self.edad.get(k.nombre)
            v = self.brillo[k.nombre] = self.brillo.get(k.nombre, 0) + ((0 if e is None else 1) - self.brillo.get(k.nombre, 0)) * 0.2
            sal.append(hsv(0.33 + (e or 0) * 0.055, 1, v * (0.55 + 0.45 * audio.energia)))
        return sal
