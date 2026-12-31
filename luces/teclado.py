"""Teclas del K530 y comunicación con el firmware nuevo por Raw HID (nada se guarda en la memoria del teclado)."""
import json
import os
from dataclasses import dataclass

VID, PID, USAGE_PAGE, USAGE = 0x0C45, 0x5004, 0xFF60, 0x61
CMD_INFO, CMD_EQ, CMD_PIXELES, CMD_ESTILO, CMD_SOLTAR = 0xE0, 0xE1, 0xE2, 0xE3, 0xE4
PROTOCOLO = 1
POR_PAQUETE = 9
ESTILOS = ["Clásico (verde a rojo)", "Arcoíris", "Un color"]


@dataclass(frozen=True)
class Tecla:
    led: int
    nombre: str
    x: float      # centro, 0 (izquierda) a 1 (derecha)
    y: float      # centro, 0 (arriba) a 1 (abajo)
    fila: int     # 0 a 4
    b0: int       # primera banda del ecualizador que cubre (0 a 13)
    b1: int       # última banda que cubre (las teclas anchas abarcan varias)
    rect: tuple   # (x, y, ancho) en unidades de tecla, para dibujar


def cargar_teclas():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "teclas.json"), encoding="utf8") as f:
        return [Tecla(**{**t, "rect": tuple(t["rect"])}) for t in json.load(f)]


def paquete_eq(bandas, picos):
    return bytes([CMD_EQ, len(bandas)]) + bytes(_b(v) for v in bandas) + bytes(_b(v) for v in picos)


def paquetes_pixeles(colores):
    """colores: lista de (r, g, b) por número de LED."""
    sal = []
    for i in range(0, len(colores), POR_PAQUETE):
        trozo = colores[i:i + POR_PAQUETE]
        ultimo = i + POR_PAQUETE >= len(colores)
        sal.append(bytes([CMD_PIXELES, i, len(trozo) | (0x80 if ultimo else 0)]) + b"".join(bytes(c) for c in trozo))
    return sal


def paquete_estilo(estilo, tono, saturacion=255, picos=True, fondo=0):
    return bytes([CMD_ESTILO, estilo, tono & 255, saturacion, int(picos), fondo])


def _b(v):
    return max(0, min(255, int(v * 255 + 0.5)))


class Teclado:
    """Solo abre la interfaz Raw HID de QMK. El firmware de fábrica no la tiene, así que con él no manda nada."""

    def __init__(self):
        self._dev = None
        self.error = None

    @property
    def conectado(self):
        return self._dev is not None

    def conectar(self):
        import hid
        if self._dev:
            return True
        for d in hid.enumerate(VID, PID):
            if d["usage_page"] == USAGE_PAGE and d["usage"] == USAGE:
                dev = hid.device()
                try:
                    dev.open_path(d["path"])
                    dev.write(b"\x00" + bytes([CMD_INFO]).ljust(32, b"\0"))
                    r = dev.read(32, 300)
                    if len(r) >= 4 and r[0] == CMD_INFO and r[1] == PROTOCOLO:
                        self._dev, self.error = dev, None
                        return True
                    self.error = "El firmware del teclado no es el de este programa"
                    dev.close()
                except OSError as e:
                    self.error = str(e)
        return False

    def enviar(self, paquete):
        if not self._dev:
            return False
        try:
            if self._dev.write(b"\x00" + paquete.ljust(32, b"\0")) < 0:
                raise OSError("escritura rechazada")
            return True
        except (OSError, ValueError) as e:
            self.error = str(e)
            self.cerrar()
            return False

    def cerrar(self):
        if self._dev:
            try:
                self._dev.close()
            finally:
                self._dev = None
