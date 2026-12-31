from utiles import *

NOMBRE = "Cartel"
DESCRIPCION = "Tu mensaje pasando por las teclas, como un cartel luminoso. Escribilo acá abajo."
TEXTO = "HOLA! ♥"


class Modo:
    def __init__(self):
        self.texto, self.columnas, self.desde = None, [], 0.0

    def cuadro(self, t, teclas, audio):
        if TEXTO != self.texto:
            self.texto, self.columnas, self.desde = TEXTO, columnas_texto(TEXTO or " "), t
        largo = len(self.columnas) + 15
        pos = ((t - self.desde) * 5.5) % largo - 14
        letras = dibujar_texto(teclas, self.columnas, pos)
        piso = 0.12 + 0.6 * audio.golpe
        return [hsv(0.55 + k.x * 0.4 - t * 0.05, 1, piso) if k.fila == 4 else hsv((k.x + pos / 14) * 0.5 + t * 0.03, 0.85, l)
                for k, l in zip(teclas, letras)]
