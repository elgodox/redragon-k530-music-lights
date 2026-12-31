import random

from utiles import *

NOMBRE = "Cazatopos"
DESCRIPCION = "Apretá la tecla que se prende antes de que se ponga roja. Las violetas son trampa: no las toques. Tenés tres vidas."


class Modo(Juego):
    def iniciar(self):
        self.puntos, self.vidas, self.limite = 0, 3, 1.7
        self.blanco, self.trampa, self.desde, self.proximo = None, False, 0.0, self.t + 0.9
        self.destello = (None, 0.0, NEGRO)

    def fallar(self, nombre):
        self.vidas -= 1
        self.destello = (nombre, self.t, (1, 0, 0))
        self.blanco, self.proximo = None, self.t + 0.45
        if self.vidas == 0:
            self.terminar()

    def pulsar(self, nombre):
        if nombre not in LUGAR or self.blanco is None:
            return
        if nombre != self.blanco or self.trampa:
            return self.fallar(nombre)
        self.puntos += 1
        self.limite = max(0.55, self.limite * 0.965)
        self.destello, self.blanco, self.proximo = (nombre, self.t, (0.2, 1, 0.4)), None, self.t + random.uniform(0.08, 0.35)
        return None

    def jugar(self, teclas, audio):
        if self.blanco is None and self.t >= self.proximo:
            self.blanco = random.choice([n for n in LUGAR if n != self.destello[0]])
            self.trampa, self.desde = self.puntos >= 5 and random.random() < 0.17, self.t
        elif self.blanco and self.t - self.desde > self.limite:
            if self.trampa:
                self.blanco, self.proximo = None, self.t + 0.2
            else:
                self.fallar(self.blanco)
        sal = []
        for k in teclas:
            c = NEGRO
            if k.nombre == self.blanco:
                pasado = (self.t - self.desde) / self.limite
                c = escalar((0.75, 0, 1), 1 if self.t * 6 % 1 < 0.6 else 0.3) if self.trampa else rampa(pasado, [(0, 1, 0.2), (1, 0.9, 0), (1, 0, 0)])
            elif k.nombre in ("Ctrl", "Win", "Alt"):
                c = (0, 0.5, 0.1) if ("Ctrl", "Win", "Alt").index(k.nombre) < self.vidas else (0.12, 0, 0)
            nombre, cuando, color = self.destello
            luz = max(0, 1 - (self.t - cuando) / 0.35)
            if luz and (k.nombre == nombre or color[0] == 1 and k.fila == 4):
                c = brillar(c, escalar(color, luz))
            sal.append(c)
        return sal

    def estado(self):
        return f"Puntos: {self.puntos}   Vidas: {self.vidas}"
