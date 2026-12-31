import random

from utiles import *

NOMBRE = "Ritmo"
DESCRIPCION = "Las notas caen con TU música: apretá la columna cuando llegan a la fila de abajo (C, V, M y coma; vale cualquier tecla de la columna)."
CARRILES = {2: (0, (0, 1, 0.3)), 3: (1, (1, 0.1, 0.1)), 6: (2, (1, 0.8, 0)), 7: (3, (0, 0.4, 1))}


class Modo(Juego):
    def iniciar(self):
        self.puntos, self.combo, self.energia, self.notas = 0, 0, 1.0, []
        self.golpes = self.platillos = None
        self.ultima, self.carril = self.t, 0
        self.destellos = {}
        self.aviso = "Poné música y seguí el ritmo"

    def soltar_nota(self, caida):
        self.carril = random.choice([c for c in range(4) if c != self.carril])
        self.notas.append((self.carril, self.t + caida, caida))
        self.ultima = self.t

    def pulsar(self, nombre):
        col = LUGAR.get(nombre, (None,))[0]
        if col not in CARRILES:
            return
        carril = CARRILES[col][0]
        cerca = [n for n in self.notas if n[0] == carril and abs(n[1] - self.t) < 0.24]
        if not cerca:
            self.combo = 0
            return
        nota = min(cerca, key=lambda n: abs(n[1] - self.t))
        self.notas.remove(nota)
        justo = abs(nota[1] - self.t) < 0.1
        self.combo += 1
        self.puntos += (3 if justo else 1) * (1 + self.combo // 10)
        self.energia = min(1.0, self.energia + 0.04)
        self.destellos[carril] = self.t
        self.aviso = "¡Perfecto!" if justo else "Bien"

    def jugar(self, teclas, audio):
        # La caída dura un número entero de golpes, así la nota llega justo con otro golpe del tema.
        caida = 1.4
        if audio.periodo:
            caida = audio.periodo * max(1, round(1.4 / audio.periodo))
        separacion = self.t - self.ultima
        if self.golpes is None:
            self.golpes, self.platillos = audio.golpes, audio.chispas
        if audio.golpes != self.golpes and separacion > 0.24:
            self.soltar_nota(caida)
        elif audio.chispas != self.platillos and separacion > 0.45 and random.random() < 0.3:
            self.soltar_nota(caida)
        elif separacion > 1.3 and audio.energia < 0.03:  # sin música marca el paso solo
            self.soltar_nota(1.4)
        self.golpes, self.platillos = audio.golpes, audio.chispas
        perdidas = [n for n in self.notas if self.t - n[1] > 0.24]
        for n in perdidas:
            self.notas.remove(n)
            self.combo, self.energia, self.aviso = 0, self.energia - 0.1, "¡Se escapó!"
        if self.energia <= 0:
            self.terminar()
        sal = []
        for k in teclas:
            col, fila = LUGAR.get(k.nombre, (None, None))
            if k.nombre == "Espacio":
                sal.append(rampa(self.energia, [(1, 0, 0), (1, 0.6, 0), (0, 0.8, 0.2)]))
            elif col not in CARRILES:
                sal.append(escalar((0.25, 0.1, 0.5), 0.25 * audio.golpe))
            else:
                carril, color = CARRILES[col]
                luz = 0.22 if fila == 3 else 0.03
                for c, llega, dura in self.notas:
                    if c == carril:
                        y = 3 - 3 * (llega - self.t) / dura
                        luz = max(luz, limitar(1.1 - abs(fila - y)))
                flash = max(0, 1 - (self.t - self.destellos.get(carril, -9)) / 0.25)
                sal.append(mezclar(escalar(color, luz), (1, 1, 1), flash))
        return sal

    def estado(self):
        return f"Puntos: {self.puntos}   Combo: {self.combo}   {self.aviso}"
