"""Efectos para cuando el teclado se apaga por falta de uso.

Cada uno recibe el avance p (de 0 a 1), las teclas, los colores del momento, un número al azar por tecla (fijo durante
todo el apagado) y el origen: dónde se tocó por última vez, en teclas (x, fila). Con p = 1 todo queda apagado.
"""
from math import sin

from utiles import *

BLANCO = (1.0, 1.0, 1.0)


def _apagar_en(momento, p, color, borde=BLANCO, ancho=0.12, brillo=0.8):
    """Apaga una tecla cuando el avance llega a su momento (0 a 1), con un destello justo antes."""
    q = p * (1 + 2 * ancho) - ancho - momento
    return mezclar(escalar(color, limitar(1 - q / ancho)), borde, limitar(1 - abs(q) / ancho) * brillo)


def desvanecer(p, teclas, colores, azar, origen):
    return [escalar(c, (1 - p) ** 1.6) for c in colores]


def cortina(p, teclas, colores, azar, origen):
    return [_apagar_en(1 - abs(k.x - 0.5) * 2, p, c) for k, c in zip(teclas, colores)]


def barrido(p, teclas, colores, azar, origen):
    return [_apagar_en(k.x, p, c) for k, c in zip(teclas, colores)]


def una_por_una(p, teclas, colores, azar, origen):
    return [_apagar_en(a, p, c, ancho=0.05) for a, c in zip(azar, colores)]


def onda_final(p, teclas, colores, azar, origen):
    lejos = [((k.x * 15 - origen[0]) ** 2 + ((k.fila - origen[1]) * 1.2) ** 2) ** 0.5 for k in teclas]
    return [_apagar_en(d / max(lejos), p, c, (0.55, 0.85, 1)) for d, c in zip(lejos, colores)]


def agujero_negro(p, teclas, colores, azar, origen):
    lejos = [((k.x * 15 - 7.5) ** 2 + ((k.fila - 2) * 2.2) ** 2) ** 0.5 for k in teclas]
    return [_apagar_en(1 - d / max(lejos), p ** 1.5, c, (1, 0.35, 0), 0.16) for d, c in zip(lejos, colores)]


def domino(p, teclas, colores, azar, origen):
    return [_apagar_en((k.fila + (k.x if k.fila % 2 == 0 else 1 - k.x)) / 5, p, c, ancho=0.05) for k, c in zip(teclas, colores)]


def tele_vieja(p, teclas, colores, azar, origen):
    sal = []
    for k, c in zip(teclas, colores):
        if p < 0.45:  # la imagen se aplasta hacia la línea del medio
            q = p / 0.45
            sal.append(mezclar(escalar(c, limitar((1 - q) * 3.2 - abs(k.fila - 2))), BLANCO, q if k.fila == 2 else 0))
        else:         # y la línea se encoge hasta un punto
            q = (p - 0.45) / 0.55
            luz = limitar(((1 - q) ** 1.6 * 7.5 - abs(k.x * 15 - 7.5)) + 0.6) if k.fila == 2 and q < 1 else 0
            sal.append(escalar((0.85, 0.95, 1), luz * limitar((1 - q) * 6)))
    return sal


def escurrir(p, teclas, colores, azar, origen):
    corrido, filas = p * p * 3 + p * 2.6, [[], [], [], [], []]
    for k, c in zip(teclas, colores):
        filas[k.fila].append((k.x, c))

    def color(x, fila):
        return min(filas[fila], key=lambda q: abs(q[0] - x))[1] if 0 <= fila <= 4 else NEGRO

    sal = []
    for k, a in zip(teclas, azar):
        de = k.fila - corrido * (0.8 + 0.2 * sin(k.x * 21)) * (1 + 0.25 * p)
        i = int(de // 1)
        sal.append(escalar(mezclar(color(k.x, i), color(k.x, i + 1), de - i), limitar((1 - p) * 8)))
    return sal


def brasas(p, teclas, colores, azar, origen):
    sal = []
    for c, a in zip(colores, azar):
        calor = max(0.35, max(c)) * (1 - p) ** 1.3 * (0.65 + 0.35 * sin(p * 26 + a * 40))
        sal.append(mezclar(escalar(c, 1 - p), (calor, calor * (0.05 + 0.3 * (1 - p) * a), 0), p * 4))
    return sal


def cortocircuito(p, teclas, colores, azar, origen):
    sal = []
    for c, a in zip(colores, azar):  # cada tecla falla por su cuenta: el teclado entero nunca parpadea junto
        chispa = (a * 97 + int(p * 9 + a * 5) * 0.618) % 1
        luz = 0 if chispa < p * 1.15 or p >= 1 else 1
        sal.append(mezclar(escalar(c, luz), (0.6, 0.8, 1), 0.9 if luz and chispa > 0.93 and 0.05 < p else 0))
    return sal


def estrellas(p, teclas, colores, azar, origen):
    corte = sorted(azar)[13]  # quedan catorce titilando, y se van de a una
    sal = []
    for c, a in zip(colores, azar):
        base = escalar(c, limitar(1 - p * 2.6))
        luz = 0.0
        if a <= corte:
            luz = limitar(p * 4) * limitar((1 - a / corte * 0.55 - p) * 7 + 0.0) * (0.65 + 0.35 * sin(p * 30 + a * 200))
        sal.append(brillar(base, (luz, luz, luz)))
    return sal


EFECTOS = {"Desvanecer": desvanecer, "Escurrir": escurrir, "Onda final": onda_final, "Cortina": cortina, "Barrido": barrido, "Dominó": domino,
           "Una por una": una_por_una, "Tele vieja": tele_vieja, "Agujero negro": agujero_negro, "Brasas": brasas, "Cortocircuito": cortocircuito, "Estrellas": estrellas}
