from utiles import *

NOMBRE = "Vúmetro estéreo"
GRUPO = "musica"
DESCRIPCION = "Dos agujas de luz, una por parlante: izquierdo arriba y derecho abajo. En el medio late el ritmo."


class Modo:
    def __init__(self):
        self.picos, self.previo = [0.0, 0.0], 0.0

    def cuadro(self, t, teclas, audio):
        dt, self.previo = t - self.previo, t
        niveles = (audio.izq, audio.der)
        self.picos = [max(n, p - 0.45 * dt) for n, p in zip(niveles, self.picos)]
        sal = []
        for k in teclas:
            if k.fila == 2:
                luz = audio.golpe * limitar(1.3 - abs(k.x - 0.5) * 2.4)
                sal.append((luz, luz, luz))
                continue
            lado = 0 if k.fila < 2 else 1
            color = rampa(k.x, [(0, 1, 0.1), (0.2, 1, 0), (1, 0.8, 0), (1, 0.05, 0)])
            luz = limitar((niveles[lado] - k.x) * 14 + 0.5)
            pico = limitar(1.4 - abs(k.x - self.picos[lado]) * 15) if self.picos[lado] > 0.04 else 0
            sal.append(brillar(escalar(color, luz), (pico, pico, pico)))
        return sal
