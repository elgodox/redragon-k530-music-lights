import ctypes
import threading
import time
from ctypes import wintypes

from utiles import *

NOMBRE = "Espejo de pantalla"
DESCRIPCION = "Las teclas toman los colores de lo que hay en tu pantalla principal. No guarda ni manda imágenes."
COLUMNAS, FILAS = 30, 10


def _capturar(u, g, pantalla, memoria, bits):
    g.StretchBlt(memoria, 0, 0, COLUMNAS, FILAS, pantalla, 0, 0, u.GetSystemMetrics(0), u.GetSystemMetrics(1), 0x00CC0020)
    g.GdiFlush()
    return bytes(bits)


class Modo:
    def __init__(self):
        self.pixeles, self.pedido, self.vistos, self.hilo = None, time.monotonic(), None, None

    def _bucle(self):
        # Sigue mirando la pantalla solo mientras el modo está en uso.
        u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
        for f in (u.GetDC, g.CreateCompatibleDC, g.CreateDIBSection, g.SelectObject):
            f.restype = ctypes.c_void_p
        u.GetDC.argtypes, u.ReleaseDC.argtypes = [ctypes.c_void_p], [ctypes.c_void_p, ctypes.c_void_p]
        g.CreateCompatibleDC.argtypes = g.DeleteDC.argtypes = g.DeleteObject.argtypes = [ctypes.c_void_p]
        g.SelectObject.argtypes = [ctypes.c_void_p] * 2
        g.CreateDIBSection.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
        g.SetStretchBltMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
        g.StretchBlt.argtypes = [ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_void_p] + [ctypes.c_int] * 4 + [wintypes.DWORD]
        cabecera = (ctypes.c_int32 * 10)(40, COLUMNAS, -FILAS, 1 | 32 << 16, 0, 0, 0, 0, 0, 0)
        puntero = ctypes.c_void_p()
        pantalla = u.GetDC(None)
        memoria = g.CreateCompatibleDC(pantalla)
        mapa = g.CreateDIBSection(pantalla, cabecera, 0, ctypes.byref(puntero), None, 0)
        try:
            g.SelectObject(memoria, mapa)
            g.SetStretchBltMode(memoria, 4)  # promedia los píxeles al achicar
            bits = (ctypes.c_ubyte * (COLUMNAS * FILAS * 4)).from_address(puntero.value)
            while time.monotonic() - self.pedido < 1:
                self.pixeles = _capturar(u, g, pantalla, memoria, bits)
                time.sleep(0.06)
        finally:
            g.DeleteDC(memoria)
            g.DeleteObject(mapa)
            u.ReleaseDC(None, pantalla)

    def cuadro(self, t, teclas, audio):
        self.pedido = time.monotonic()
        if self.hilo is None or not self.hilo.is_alive():
            self.hilo = threading.Thread(target=self._bucle, daemon=True)
            self.hilo.start()
        p = self.pixeles
        if p is None:
            return [NEGRO] * len(teclas)
        nuevos = []
        for k in teclas:
            x, y, w = k.rect
            cols, suma = range(int(x * 2), max(int(x * 2) + 1, min(COLUMNAS, int((x + w) * 2)))), [0, 0, 0]
            for c in cols:
                for f in (y * 2, y * 2 + 1):
                    i = (f * COLUMNAS + c) * 4
                    suma = [suma[0] + p[i + 2], suma[1] + p[i + 1], suma[2] + p[i]]
            # Los LED se ven lavados con colores claros: se sube el contraste entre canales.
            c = [(v / (len(cols) * 2 * 255)) ** 1.8 for v in suma]
            gris = min(c) * 0.6
            nuevos.append(tuple(limitar((v - gris) * 1.5) for v in c))
        self.vistos = nuevos if self.vistos is None else [mezclar(a, b, 0.25) for a, b in zip(self.vistos, nuevos)]
        return self.vistos
