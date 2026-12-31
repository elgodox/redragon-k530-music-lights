from utiles import *

NOMBRE = "Balde de pintura"
DESCRIPCION = "Cada tecla derrama un color nuevo que se extiende hasta cubrir todo el teclado. Si dejás de tocar, se apaga."
SE_APAGA = "Escurrir"


class Modo(Tacto):
    DURA = 1.8

    def iniciar(self):
        self.capas, self.color = [], {}

    def al_apagarse(self):  # el próximo color se derrama sobre el teclado apagado, no sobre el anterior
        self.capas, self.color = [], {}

    def al_tocar(self, toque):
        self.capas = self.capas[-7:] + [toque]

    def pintar(self, teclas):
        sal = []
        for k in teclas:
            c, borde = self.color.get(k.nombre, (0.02, 0.02, 0.04)), 0.0
            for q in self.capas:
                d = ((k.x * 15 - q.x) ** 2 + ((k.fila - q.fila) * 1.2) ** 2) ** 0.5
                frente = (self.t - q.t) * 12 - d
                c = mezclar(c, hsv(q.tono, 1, 0.75), frente + 0.5)
                borde = max(borde, limitar(1 - abs(frente) / 0.9))
            sal.append(mezclar(c, (1, 1, 1), borde * 0.55))
        secas = [q for q in self.capas if self.t - q.t > self.DURA]
        if secas:  # ya cubrieron todo: pasan a ser el color de base
            self.color = {k.nombre: hsv(secas[-1].tono, 1, 0.75) for k in teclas}
            self.capas = [q for q in self.capas if q not in secas]
        return sal
