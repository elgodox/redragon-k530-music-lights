import random

from utiles import *

NOMBRE = "Pong"
DESCRIPCION = "Devolvé la pelota apretando la tecla del borde justo cuando llega: 1 Q A Z a la izquierda; 0 P ; / a la derecha. Si nadie toca la derecha, juega la PC. A 5 puntos."


class Modo(Juego):
    def iniciar(self):
        self.goles, self.humano, self.puntos, self.peloteo = [0, 0], False, 0, 0
        self.marcador = None
        self.sacar(random.choice((0, 1)))

    def sacar(self, hacia):
        self.peloteo, self.dura = 0, 1.5
        self.tirar(1 - hacia, random.randrange(4), 0.7)

    def tirar(self, desde, fila, espera=0.0):
        self.hacia, self.fila_a, self.fila_b = 1 - desde, fila, random.randrange(4)
        self.sale = self.t + espera
        self.llega = self.sale + self.dura
        self.cpu = random.random() < min(0.95, 0.97 - self.peloteo * 0.012)

    def pulsar(self, nombre):
        col, fila = LUGAR.get(nombre, (None, None))
        if col == 9:
            self.humano = True
        lado = {0: 0, 9: 1}.get(col)
        if lado == self.hacia and fila == self.fila_b and abs(self.t - self.llega) < 0.3 and not self.marcador:
            self.devolver()

    def devolver(self):
        self.peloteo += 1
        self.puntos = max(self.puntos, self.peloteo)
        self.dura = max(0.6, self.dura * 0.94)
        self.tirar(self.hacia, self.fila_b)

    def jugar(self, teclas, audio):
        if self.marcador:
            if self.t < self.marcador:
                texto = texto_fijo(teclas, "%d %d" % tuple(self.goles))
                return [escalar((0.2, 0.7, 1) if k.x < 0.5 else (1, 0.5, 0.1), l) for k, l in zip(teclas, texto)]
            self.marcador = None
            if max(self.goles) == 5:
                self.terminar(gano=self.goles[0] == 5 or self.humano)
                return self.final(teclas)
            self.sacar(self.saca)
        if self.hacia == 1 and not self.humano and self.cpu and self.t >= self.llega:
            self.devolver()
        elif self.t > self.llega + 0.3:
            self.goles[1 - self.hacia] += 1
            self.saca, self.marcador = self.hacia, self.t + 1.6
        p = limitar((self.t - self.sale) / self.dura)
        x = 9 * p if self.hacia else 9 * (1 - p)
        y = self.fila_a + (self.fila_b - self.fila_a) * p
        cerca = p > 0.8
        sal = []
        for k in teclas:
            if k.nombre not in LUGAR:
                sal.append((0, 0.03, 0.08))
                continue
            c, f = LUGAR[k.nombre]
            base = (0, 0.12, 0.25) if c == 0 else (0.25, 0.10, 0) if c == 9 else NEGRO
            if cerca and c == 9 * self.hacia and f == self.fila_b:
                base = (0.1, 0.6, 1) if c == 0 else (1, 0.45, 0)
            pelota = limitar(1.25 - ((c - x) ** 2 + (f - y) ** 2) ** 0.5)
            sal.append(brillar(base, (pelota, pelota, pelota)))
        return sal

    def estado(self):
        return f"Izquierda {self.goles[0]} – {self.goles[1]} {'Derecha' if self.humano else 'PC'}   Peloteo: {self.peloteo}"
