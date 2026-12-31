"""Hace cuánto se tocó el teclado, sin mirar qué tecla fue.

Windows informa la hora de la última actividad, sea de teclado o de mouse. Si el puntero no se movió ni cambió
ningún botón, fue el teclado. (La rueda del mouse cuenta como teclado: no hay forma de distinguirla así.)
"""
import ctypes
import time
from ctypes import wintypes


class _Ultima(ctypes.Structure):
    _fields_ = [("largo", wintypes.UINT), ("hora", wintypes.DWORD)]


class Actividad:
    def __init__(self):
        self._u = ctypes.WinDLL("user32")
        self._hora = self._mouse = None
        self._teclado = time.monotonic()

    def segundos(self):
        d = _Ultima(ctypes.sizeof(_Ultima), 0)
        self._u.GetLastInputInfo(ctypes.byref(d))
        if d.hora != self._hora:
            p = wintypes.POINT()
            self._u.GetCursorPos(ctypes.byref(p))
            mouse = (p.x, p.y, *(self._u.GetAsyncKeyState(b) & 0x8001 for b in (1, 2, 4, 5, 6)))
            if mouse == self._mouse:
                self._teclado = time.monotonic()
            self._hora, self._mouse = d.hora, mouse
        return time.monotonic() - self._teclado
