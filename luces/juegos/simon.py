import random

from utiles import *

NOMBRE = "Simón"
DESCRIPCION = "Mirá la secuencia de colores y repetila. Cada ronda suma uno. Podés tocar cualquier tecla de cada zona."
COLORES = [(1, 0.05, 0.02), (1, 0.7, 0), (0, 1, 0.15), (0, 0.35, 1)]
ZONA = [0, 0, 0, 1, 1, 2, 2, 3, 3, 3]


class Modo(Juego):
    def iniciar(self):
        self.secuencia, self.puntos = [], 0
        self.nueva_ronda(1.0)

    def nueva_ronda(self, espera):
        self.secuencia.append(random.randrange(4))
        self.paso, self.mostrando, self.desde = 0, True, self.t + espera
        self.prendida, self.apagar = None, 0.0

    def pulsar(self, nombre):
        if self.mostrando or nombre not in LUGAR:
            return
        zona = ZONA[LUGAR[nombre][0]]
        self.prendida, self.apagar = zona, self.t + 0.25
        if zona != self.secuencia[self.paso]:
            self.terminar()
            return
        self.paso += 1
        if self.paso == len(self.secuencia):
            self.puntos = len(self.secuencia)
            self.nueva_ronda(1.1)
            self.prendida, self.apagar = zona, self.t + 0.25

    def jugar(self, teclas, audio):
        if self.mostrando and self.t >= self.desde:
            dura = max(0.26, 0.55 - len(self.secuencia) * 0.02)
            i = int((self.t - self.desde) / dura)
            if i >= len(self.secuencia):
                self.mostrando = False
            else:
                self.prendida, self.apagar = self.secuencia[i], self.desde + (i + 0.72) * dura
        activa = self.prendida if self.t < self.apagar else None
        turno = 0 if self.mostrando else 0.35 + 0.15 * abs((self.t * 1.6) % 2 - 1)
        sal = []
        for k in teclas:
            if k.nombre in LUGAR:
                z = ZONA[LUGAR[k.nombre][0]]
                sal.append(escalar(COLORES[z], 1 if z == activa else 0.10))
            else:
                sal.append((turno, turno, turno) if k.nombre == "Espacio" else NEGRO)
        return sal

    def estado(self):
        return f"Ronda {len(self.secuencia)}   " + ("Mirá…" if self.mostrando else "¡Te toca!")
