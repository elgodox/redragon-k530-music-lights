import random

from utiles import *

NOMBRE = "Reflejos"
DESCRIPCION = "Esperá a que se prenda una tecla y apretala lo más rápido que puedas. Cinco intentos; el resultado es tu promedio en milisegundos."


class Modo(Juego):
    menos_es_mejor = True

    def iniciar(self):
        self.tiempos, self.puntos, self.aviso = [], 0, "Atento…"
        self.preparar(1.0)

    def preparar(self, extra=0.0):
        self.blanco, self.sale, self.error = random.choice(list(LUGAR)), self.t + extra + random.uniform(1.0, 3.2), -9.0

    def pulsar(self, nombre):
        if nombre not in LUGAR:
            return
        if self.t < self.sale or nombre != self.blanco:
            self.aviso = "¡Muy temprano!" if self.t < self.sale else "¡Esa no era!"
            self.preparar(0.5)
            self.error = self.t
            return
        ms = round((self.t - self.sale) * 1000)
        self.tiempos.append(ms)
        self.puntos, self.aviso = round(sum(self.tiempos) / len(self.tiempos)), f"{ms} ms"
        if len(self.tiempos) == 5:
            self.terminar(gano=True)
        else:
            self.preparar()

    def jugar(self, teclas, audio):
        rojo = max(0, 1 - (self.t - self.error) / 0.4)
        sal = []
        for k in teclas:
            if self.t >= self.sale and k.nombre == self.blanco:
                sal.append((1, 1, 1))
            elif k.fila == 4:
                sal.append((rojo, 0.05, 0.12))
            else:
                sal.append((rojo * 0.5, 0, 0))
        return sal

    def estado(self):
        return f"Intento {min(5, len(self.tiempos) + 1)} de 5   {self.aviso}   Promedio: {self.puntos} ms"
