"""Herramientas para escribir modos y juegos. En un modo propio: from utiles import *"""
import unicodedata
from colorsys import hsv_to_rgb

NEGRO = (0.0, 0.0, 0.0)
# Las 40 teclas de letras y números forman una grilla pareja de 10 x 4.
LETRAS = ("1234567890", "QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./")
LUGAR = {n: (c, f) for f, fila in enumerate(LETRAS) for c, n in enumerate(fila)}  # "Q" -> (0, 1)


def limitar(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def hsv(h, s=1.0, v=1.0):
    return hsv_to_rgb(h % 1.0, limitar(s), limitar(v))


def escalar(c, k):
    return (c[0] * k, c[1] * k, c[2] * k)


def mezclar(a, b, t):
    t = limitar(t)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def brillar(a, b):
    """Superpone dos luces quedándose con la más fuerte de cada color."""
    return (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))


def interpolar(valores, x):
    """Lee una lista como si fuera continua, con x de 0 a 1."""
    p = limitar(x) * (len(valores) - 1)
    i = min(int(p), len(valores) - 2)
    return float(valores[i] + (valores[i + 1] - valores[i]) * (p - i))


def rampa(v, colores):
    """Color intermedio de una lista de colores, con v de 0 a 1."""
    p = limitar(v) * (len(colores) - 1)
    i = min(int(p), len(colores) - 2)
    return mezclar(colores[i], colores[i + 1], p - i)


def indices(teclas):
    return {k.nombre: i for i, k in enumerate(teclas)}


def vecinas(teclas, solo=None):
    """Para cada tecla, los nombres de las que la tocan."""
    ks = [k for k in teclas if solo is None or k.nombre in solo]
    sal = {k.nombre: [] for k in ks}
    for a in ks:
        for b in ks:
            ax, ay, aw = a.rect
            bx, by, bw = b.rect
            if ay == by and (abs(ax + aw - bx) < 0.01 or abs(bx + bw - ax) < 0.01):
                sal[a.nombre].append(b.nombre)
            elif abs(ay - by) == 1 and min(ax + aw, bx + bw) - max(ax, bx) > 0.2:
                sal[a.nombre].append(b.nombre)
    return sal


# Letra de 3 x 4: cada dígito es una fila y sus tres bits, las columnas.
_FUENTE = {
    "0": "7557", "1": "2622", "2": "6127", "3": "7317", "4": "5571", "5": "7616", "6": "4757", "7": "7122", "8": "7757", "9": "7571",
    "A": "2575", "B": "6757", "C": "3443", "D": "6556", "E": "7647", "F": "7464", "G": "3457", "H": "5755", "I": "7227", "J": "1157",
    "K": "5665", "L": "4447", "M": "5775", "N": "6555", "Ñ": "7065", "O": "2552", "P": "7574", "Q": "2563", "R": "6565", "S": "3616",
    "T": "7222", "U": "5557", "V": "5552", "W": "5577", "X": "5225", "Y": "5522", "Z": "7247", " ": "0000", ".": "0002", ",": "0024",
    "!": "2202", "?": "7202", "-": "0070", ":": "2020", "'": "2200", "+": "0272", "/": "1244", "(": "2442", ")": "2112", "%": "5125",
    "#": "5757", "=": "0707", "*": "5250", "♥": "5720", "$": "3636", "@": "7577",
}


def columnas_texto(texto):
    """Convierte un texto en columnas de 4 luces, para dibujar_texto."""
    sal = []
    for ch in texto.upper():
        if ch not in _FUENTE:
            ch = unicodedata.normalize("NFD", ch)[0]
        filas = [int(d) for d in _FUENTE.get(ch, "0000")]
        sal += [tuple(f >> b & 1 for f in filas) for b in (2, 1, 0)] + [(0, 0, 0, 0)]
    return sal[:-1]


def dibujar_texto(teclas, columnas, corrimiento):
    """Brillo de cada tecla (0 a 1) con el texto corrido. Usa las cuatro filas de arriba.

    Cada tecla es una columna, contando desde la izquierda de su fila (1, Q, A y Z son la columna 1). Como las
    filas están corridas, las letras salen algo inclinadas pero nítidas.
    """
    entero = int(corrimiento // 1)
    paso = limitar((corrimiento - entero - 0.6) / 0.4)  # queda quieto y cambia rápido, para que se lea
    lugar, sal = {}, []
    for k in teclas:
        i = lugar[k.fila] = lugar.get(k.fila, -1) + 1
        if k.fila > 3:
            sal.append(0.0)
            continue
        ahora, despues = (columnas[c][k.fila] if 0 <= c < len(columnas) else 0 for c in (i + entero, i + entero + 1))
        sal.append(ahora + (despues - ahora) * paso)
    return sal


def texto_fijo(teclas, texto):
    """Un texto corto y quieto, centrado sobre las letras."""
    columnas = columnas_texto(texto)
    return dibujar_texto(teclas, columnas, -max(0, round(5.5 - (len(columnas) - 1) / 2)))


class Juego:
    """Base de los minijuegos: hay que escribir iniciar(), jugar() y pulsar()."""

    puntos = 0
    terminado = False
    gano = False
    menos_es_mejor = False

    def __init__(self):
        self.t = self.dt = self.t_fin = 0.0
        self.iniciar()

    def iniciar(self):
        pass

    def jugar(self, teclas, audio):
        raise NotImplementedError

    def pulsar(self, nombre):
        pass

    def soltar(self, nombre):
        pass

    def estado(self):
        return f"Puntos: {self.puntos}"

    def terminar(self, gano=False):
        self.terminado, self.gano, self.t_fin = True, gano, self.t

    def tecla(self, nombre, apretada):
        if self.terminado:
            if apretada and nombre in ("Espacio", "Enter") and self.t - self.t_fin > 0.6:
                self.terminado = self.gano = False
                self.iniciar()
        elif apretada:
            self.pulsar(nombre)
        else:
            self.soltar(nombre)

    def cuadro(self, t, teclas, audio):
        self.dt, self.t = min(0.1, max(0.0, t - self.t)), t
        return self.final(teclas) if self.terminado else self.jugar(teclas, audio)

    def final(self, teclas):
        """Una ola de color, el puntaje escrito y la barra titilando para volver a jugar."""
        edad = self.t - self.t_fin
        color = (0.1, 1.0, 0.3) if self.gano else (1.0, 0.08, 0.05)
        letras = texto_fijo(teclas, str(self.puntos)) if edad > 0.7 else [0] * len(teclas)
        sal = []
        for k, l in zip(teclas, letras):
            ola = limitar(1 - abs(k.x * 1.4 - edad * 2) * 3)
            c = brillar(escalar(color, ola), escalar((1, 1, 1), l))
            if k.nombre == "Espacio" and edad > 0.7:
                c = escalar(color, 1.0 if edad * 2 % 1 < 0.5 else 0.15)
            sal.append(c)
        return sal


class Toque:
    """Una tecla que se tocó: .nombre, .x y .fila (en teclas, desde la izquierda y desde arriba), .t, .tono y .suelta."""

    def __init__(self, tecla, t, tono):
        self.nombre, self.x, self.fila, self.t, self.tono, self.suelta = tecla.nombre, tecla.x * 15, tecla.fila, t, tono, None


class Tacto:
    """Base de los modos que reaccionan al tocar: hay que escribir pintar(teclas), que devuelve los colores.

    self.toques     los toques recientes, del más viejo al más nuevo (duran DURA segundos desde que se suelta la tecla)
    self.apretadas  los que siguen apretados ahora, por nombre
    self.t, self.dt reloj del modo y tiempo desde el cuadro anterior
    al_tocar(toque) se puede definir para hacer algo en el momento
    Con SE_APAGA = "Desvanecer" (u otro efecto) en el archivo, el modo viene configurado para apagarse si no se toca el
    teclado. Al terminar de apagarse, por eso o por lo elegido en la ventana, se llama a al_apagarse()
    """

    DURA = 1.5
    ajustes = {"tacto_varios": True, "tacto_tono": 150}  # el programa pone acá los elegidos en la ventana

    def __init__(self):
        from teclado import cargar_teclas
        self.lugares = {k.nombre: k for k in cargar_teclas()}
        self.t = self.dt = 0.0
        self.toques, self.apretadas, self.cuenta = [], {}, 0
        self.iniciar()

    def iniciar(self):
        pass

    def al_tocar(self, toque):
        pass

    def al_apagarse(self):
        pass

    def tono(self):
        """El color del próximo toque: siempre distinto del anterior, o variaciones del elegido."""
        self.cuenta += 1
        if self.ajustes["tacto_varios"]:
            return (self.cuenta * 0.381966) % 1
        return (self.ajustes["tacto_tono"] / 255 + (self.cuenta % 3 - 1) * 0.025) % 1

    def tecla(self, nombre, apretada):
        if not apretada:
            toque = self.apretadas.pop(nombre, None)
            if toque:
                toque.suelta = self.t
        elif nombre in self.lugares and nombre not in self.apretadas:
            toque = self.apretadas[nombre] = Toque(self.lugares[nombre], self.t, self.tono())
            self.toques = self.toques[-24:] + [toque]
            self.al_tocar(toque)

    def cuadro(self, t, teclas, audio):
        self.dt, self.t = limitar(t - self.t, 0, 0.1), t
        self.toques = [q for q in self.toques if t - q.t < self.DURA or q.nombre in self.apretadas and self.apretadas[q.nombre] is q
                       or q.suelta is not None and t - q.suelta < self.DURA]
        return self.pintar(teclas)

    def pintar(self, teclas):
        raise NotImplementedError
