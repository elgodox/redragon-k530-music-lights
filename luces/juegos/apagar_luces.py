import random

from utiles import *

NOMBRE = "Apagá las luces"
DESCRIPCION = "Rompecabezas: cada tecla que tocás se invierte junto con sus vecinas. Dejá todo apagado para pasar de nivel. Borrar reinicia el nivel."


class Modo(Juego):
    def iniciar(self):
        self.nivel, self.cerca, self.festejo = 1, None, None
        self.puntos, self.toques, self.prendidas, self.inicial = 0, 0, set(), set()

    def armar(self):
        self.prendidas = set()
        while not self.prendidas:
            for n in random.sample(list(LUGAR), min(12, self.nivel + 1)):
                self.prendidas ^= {n, *self.cerca[n]}
        self.inicial, self.toques, self.festejo = set(self.prendidas), 0, None

    def pulsar(self, nombre):
        if self.festejo is not None or self.cerca is None:
            return
        if nombre == "Borrar":
            self.prendidas, self.toques = set(self.inicial), 0
        elif nombre in LUGAR:
            self.prendidas ^= {nombre, *self.cerca[nombre]}
            self.toques += 1
            if not self.prendidas:
                self.puntos, self.festejo = self.nivel, self.t

    def jugar(self, teclas, audio):
        if self.cerca is None:
            self.cerca = vecinas(teclas, LUGAR)
            self.armar()
        if self.festejo is not None and self.t - self.festejo > 1.2:
            self.nivel += 1
            self.armar()
        sal = []
        for k in teclas:
            if self.festejo is not None:
                sal.append(hsv(0.33 + k.x * 0.3, 1, limitar(1 - abs(k.x * 1.3 - (self.t - self.festejo) * 1.7) * 3)))
            elif k.nombre in self.prendidas:
                sal.append((1, 0.55, 0.05))
            else:
                sal.append((0, 0.02, 0.07) if k.nombre in LUGAR else NEGRO)
        return sal

    def estado(self):
        return f"Nivel {self.nivel}   Prendidas: {len(self.prendidas)}   Toques: {self.toques}"
