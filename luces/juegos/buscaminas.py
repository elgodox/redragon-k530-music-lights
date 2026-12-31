import random

from utiles import *

NOMBRE = "Buscaminas"
DESCRIPCION = "Hay 6 minas en las letras y números. Al abrir una tecla, el color dice cuántas la tocan: azul 1, verde 2, amarillo 3, rojo 4 o más. Shift + tecla pone una bandera."
COLOR = [(0, 0, 0), (0, 0.15, 1), (0, 0.9, 0.1), (1, 0.75, 0), (1, 0.12, 0), (1, 0, 0), (1, 0, 0)]


class Modo(Juego):
    menos_es_mejor = True

    def iniciar(self):
        self.minas, self.abiertas, self.banderas, self.shift = None, {}, set(), False
        self.cerca, self.puntos, self.empezo, self.exploto = None, 0, None, None

    def abrir(self, nombre):
        pendientes = [nombre]
        while pendientes:
            n = pendientes.pop()
            if n in self.abiertas:
                continue
            self.abiertas[n] = sum(v in self.minas for v in self.cerca[n])
            self.banderas.discard(n)
            if self.abiertas[n] == 0:
                pendientes += self.cerca[n]

    def pulsar(self, nombre):
        if nombre in ("Shift", "ShiftD"):
            self.shift = True
        if nombre not in LUGAR or self.cerca is None or self.exploto is not None or nombre in self.abiertas:
            return
        if self.shift:
            self.banderas ^= {nombre}
            return
        if nombre in self.banderas:
            return
        if self.minas is None:  # la primera siempre es segura
            libres = [n for n in LUGAR if n != nombre and n not in self.cerca[nombre]]
            self.minas, self.empezo = set(random.sample(libres, 6)), self.t
        if nombre in self.minas:
            self.exploto = self.t
            return
        self.abrir(nombre)
        if len(self.abiertas) == 34:
            self.puntos = round(self.t - self.empezo)
            self.terminar(gano=True)

    def soltar(self, nombre):
        if nombre in ("Shift", "ShiftD"):
            self.shift = False

    def jugar(self, teclas, audio):
        if self.cerca is None:
            self.cerca = vecinas(teclas, LUGAR)
        if self.exploto is not None and self.t - self.exploto > 2.5:
            self.puntos = len(self.abiertas)
            self.terminar()
        sal = []
        for k in teclas:
            n = k.nombre
            if n not in LUGAR:
                sal.append((0.5, 0, 0.5) if n in ("Shift", "ShiftD") and self.shift else NEGRO)
            elif self.exploto is not None and n in self.minas:
                sal.append(escalar((1, 0.15, 0), 1 if (self.t - self.exploto) * 5 % 1 < 0.6 else 0.2))
            elif n in self.banderas:
                sal.append((0.9, 0, 0.8))
            elif n in self.abiertas:
                sal.append(COLOR[self.abiertas[n]])
            else:
                sal.append((0.22, 0.23, 0.28))
        return sal

    def estado(self):
        tiempo = 0 if self.empezo is None else int(self.t - self.empezo)
        if self.terminado:
            return f"¡Ganaste en {self.puntos} segundos!" if self.gano else "¡Bum! Tocaste una mina"
        return f"Faltan {34 - len(self.abiertas)} teclas   Banderas: {len(self.banderas)} de 6   Tiempo: {tiempo} s"
