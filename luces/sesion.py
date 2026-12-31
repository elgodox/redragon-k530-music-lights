"""Avisa si Windows está bloqueado y si hay una pantalla protegida tapando el escritorio.

Con la pantalla de bloqueo, el pedido de permiso de administrador o Ctrl+Alt+Supr, Windows deja de contarles a los
programas qué pasa con el teclado: si había una tecla apretada, nunca llega el aviso de que se soltó.
"""
import ctypes
from ctypes import wintypes as w

_INFO_AMPLIADA, _ACTUAL, _BLOQUEADA = 25, 0xFFFFFFFF, 0


class _Info(ctypes.Structure):
    # Los datos van alineados a 8 bytes; después de estos campos hay más, que no hacen falta.
    _fields_ = [("nivel", w.DWORD), ("_relleno", w.DWORD), ("sesion", w.ULONG), ("conexion", ctypes.c_int), ("marcas", w.LONG)]


class Sesion:
    def __init__(self):
        self._t, self._u = ctypes.WinDLL("wtsapi32"), ctypes.WinDLL("user32")
        self._t.WTSQuerySessionInformationW.argtypes = [w.HANDLE, w.DWORD, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(w.DWORD)]
        self._t.WTSFreeMemory.argtypes = [ctypes.c_void_p]
        self._u.OpenInputDesktop.restype, self._u.OpenInputDesktop.argtypes = w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]
        self._u.GetUserObjectInformationW.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD, ctypes.POINTER(w.DWORD)]
        self._u.CloseDesktop.argtypes = [w.HANDLE]

    def info(self):
        """(número de sesión, marcas) o None si Windows no contesta."""
        p, n = ctypes.c_void_p(), w.DWORD()
        if not self._t.WTSQuerySessionInformationW(None, _ACTUAL, _INFO_AMPLIADA, ctypes.byref(p), ctypes.byref(n)):
            return None
        try:
            i = _Info.from_address(p.value)
            return (i.sesion, i.marcas) if n.value >= ctypes.sizeof(_Info) and i.nivel == 1 else None
        finally:
            self._t.WTSFreeMemory(p)

    def tapado(self):
        """Hay a la vista un escritorio que no es el del usuario."""
        d = self._u.OpenInputDesktop(0, False, 0x0001)
        if not d:
            return True  # el de la pantalla de bloqueo no se deja abrir
        try:
            b, n = ctypes.create_unicode_buffer(64), w.DWORD()
            return not self._u.GetUserObjectInformationW(d, 2, b, ctypes.sizeof(b), ctypes.byref(n)) or b.value.lower() != "default"
        finally:
            self._u.CloseDesktop(d)

    def estado(self):
        """(bloqueado, tapado)"""
        i = self.info()
        bloqueado = i is not None and i[1] == _BLOQUEADA
        return bloqueado, bloqueado or self.tapado()
