from math import sin

from utiles import *

NOMBRE = "Fuego musical"
GRUPO = "musica"
DESCRIPCION = "Llamas que crecen con cada frecuencia. En silencio quedan las brasas."
LLAMA = [(0, 0, 0), (0.45, 0.0, 0), (1, 0.12, 0), (1, 0.45, 0), (1, 0.85, 0.15), (1, 1, 0.75)]


def cuadro(t, teclas, audio):
    sal = []
    for k in teclas:
        x = k.x * 15
        ruido = 0.5 + 0.25 * sin(x * 1.7 + t * 7.3) * sin(k.y * 5 + t * 9.1) + 0.25 * sin(x * 0.9 - t * 5.2 + k.y * 7)
        calor = 0.28 + interpolar(audio.bandas, k.x) * 1.05 + 0.25 * audio.golpe
        sal.append(rampa(calor - (1 - k.y) * 0.85 + (ruido - 0.5) * 0.55, LLAMA))
    return sal
