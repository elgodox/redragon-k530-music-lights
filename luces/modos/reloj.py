import time

from utiles import *

NOMBRE = "Reloj"
DESCRIPCION = "La hora pasando por las teclas. La fila de abajo se llena con los segundos."


def cuadro(t, teclas, audio):
    ahora = time.localtime()
    columnas = columnas_texto(time.strftime("%H:%M", ahora))
    largo = len(columnas) + 13
    letras = dibujar_texto(teclas, columnas, (t * 4.5) % largo - 13)
    segundos = (ahora.tm_sec + time.time() % 1) / 60
    sal = []
    for k, l in zip(teclas, letras):
        if k.fila == 4:
            x, _, w = k.rect
            sal.append(escalar((1, 0.35, 0), 0.04 + 0.8 * limitar((segundos * 15 - x) / w)))
        else:
            sal.append(escalar((0, 0.75, 1), l))
    return sal
