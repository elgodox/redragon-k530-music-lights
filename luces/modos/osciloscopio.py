from utiles import *

NOMBRE = "Osciloscopio"
GRUPO = "musica"
DESCRIPCION = "Dibuja la forma real de la onda de sonido cruzando el teclado."


def cuadro(t, teclas, audio):
    tono = 0.45 - audio.momento.intensidad * 0.45
    sal = []
    for k in teclas:
        y = 2 - interpolar(audio.onda, k.x) * 2
        luz = limitar(1.15 - abs(k.fila - y) / 0.95)
        sal.append(mezclar(hsv(tono, 1, luz), (luz, luz, luz), max(0, luz - 0.75) * 2))
    return sal
