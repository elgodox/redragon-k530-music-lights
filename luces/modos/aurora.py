from math import sin

from utiles import *

NOMBRE = "Aurora"
DESCRIPCION = "Cortinas de luz verde y violeta que ondulan despacio, como en el polo."


def cuadro(t, teclas, audio):
    sal = []
    for k in teclas:
        x = k.x * 6
        cortina = sin(x + t * 0.35) + sin(x * 1.7 - t * 0.27 + 1) * 0.7 + sin(x * 0.6 + t * 0.6) * 0.5
        alto = limitar(1.1 - abs(k.fila - 1.7 - cortina * 0.9) / 2.2)
        tono = 0.40 + 0.09 * cortina + 0.22 * k.y * (0.5 + 0.5 * sin(t * 0.2 + x * 0.5))
        sal.append(hsv(tono, 0.95, alto ** 1.7 * (0.55 + 0.45 * audio.medios + 0.12 * sin(t * 3 + x * 5))))
    return sal
