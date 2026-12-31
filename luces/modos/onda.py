from utiles import *

NOMBRE = "Onda"
DESCRIPCION = "Un arcoíris que cruza el teclado en diagonal."


def cuadro(t, teclas, audio):
    return [hsv(k.x * 0.7 + k.y * 0.2 - t * 0.15) for k in teclas]
