import random

from utiles import *

NOMBRE = "Viborita"
DESCRIPCION = "Comé los puntos rojos sin morderte la cola. Movés con W A S D (o I J K L, o las flechas). Los bordes se atraviesan."
RUMBOS = {"W": (0, -1), "A": (-1, 0), "S": (0, 1), "D": (1, 0), "I": (0, -1), "J": (-1, 0), "K": (0, 1), "L": (1, 0),
          "Arriba": (0, -1), "Izquierda": (-1, 0), "Abajo": (0, 1), "Derecha": (1, 0)}


class Modo(Juego):
    def iniciar(self):
        self.cuerpo, self.rumbo, self.cola = [(4, 1), (3, 1), (2, 1)], (1, 0), []
        self.puntos, self.proximo = 0, self.t + 0.9
        self.poner_comida()

    def poner_comida(self):
        self.comida = random.choice([(c, f) for c in range(10) for f in range(4) if (c, f) not in self.cuerpo])

    def pulsar(self, nombre):
        r = RUMBOS.get(nombre)
        ultimo = self.cola[-1] if self.cola else self.rumbo
        if r and r != ultimo and (r[0] + ultimo[0], r[1] + ultimo[1]) != (0, 0) and len(self.cola) < 2:
            self.cola.append(r)

    def avanzar(self):
        if self.cola:
            self.rumbo = self.cola.pop(0)
        c, f = self.cuerpo[0]
        nueva = ((c + self.rumbo[0]) % 10, (f + self.rumbo[1]) % 4)
        come = nueva == self.comida
        if nueva in (self.cuerpo if come else self.cuerpo[:-1]):
            return self.terminar()
        self.cuerpo.insert(0, nueva)
        if not come:
            self.cuerpo.pop()
            return None
        self.puntos += 1
        if len(self.cuerpo) == 40:
            return self.terminar(gano=True)
        return self.poner_comida()

    def jugar(self, teclas, audio):
        if self.t >= self.proximo:
            self.proximo = self.t + max(0.17, 0.46 - self.puntos * 0.014)
            self.avanzar()
        sal = []
        for k in teclas:
            lugar = LUGAR.get(k.nombre)
            if lugar is None:
                sal.append((0, 0.02, 0.09))
            elif lugar in self.cuerpo:
                i = self.cuerpo.index(lugar)
                sal.append((0.7, 1, 0.5) if i == 0 else hsv(0.33 + i * 0.012, 1, max(0.3, 1 - i * 0.05)))
            elif lugar == self.comida:
                sal.append(escalar((1, 0.05, 0.02), 0.65 + 0.35 * abs((self.t * 2.5) % 2 - 1)))
            else:
                sal.append(NEGRO)
        return sal
