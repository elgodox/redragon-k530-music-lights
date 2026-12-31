from utiles import *

NOMBRE = "Espejo"
GRUPO = "musica"
DESCRIPCION = "Un ecualizador simétrico: los graves nacen en el centro y los agudos se abren a los costados."


def cuadro(t, teclas, audio):
    sal = []
    for k in teclas:
        d = abs(k.x - 0.5) * 2
        nivel = interpolar(audio.bandas, d) * 5
        alto = 4 - k.fila
        sal.append(hsv(0.92 - d * 0.42 + t * 0.03, 1 - 0.5 * audio.golpe * (d < 0.25), limitar(nivel - alto)))
    return sal
