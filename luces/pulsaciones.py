"""Avisa qué tecla del K530 se tocó, para saber desde dónde sale la luz.

Funciona con cualquier ventana al frente, por eso se limita a propósito: escucha solo el K530, solo mientras está
elegido un modo que lo necesita, y pasa la posición de la tecla en el momento. No guarda, no anota ni manda nada.
"""
import ctypes
import threading
from ctypes import wintypes as w

from bandeja import LRESULT, WNDPROC, _Clase

_NORMALES = dict(zip([1, *range(2, 14), 14, 15, *range(16, 28), 43, 58, *range(30, 41), 28, 42, *range(44, 54), 54, 29, 56, 57],
                     "Esc 1 2 3 4 5 6 7 8 9 0 - = Borrar Tab Q W E R T Y U I O P [ ] \\ Mayús A S D F G H J K L ; ' Enter Shift Z X C V B N M , . / ShiftD Ctrl Alt Espacio".split()))
# Con Fn el teclado manda otras teclas (F1, flechas...): se traducen a la que se tocó de verdad.
_NORMALES.update({41: "Esc", 87: "-", 88: "=", **{59 + i: n for i, n in enumerate("1234567890")}})
_EXTENDIDAS = {29: "CtrlD", 56: "AltGr", 91: "Win", 93: "Menú", 72: "W", 75: "A", 80: "S", 77: "D", 71: "[", 79: "]", 73: ";", 81: "'",
               82: ".", 83: "/", 55: "P", 16: "H", 34: "J", 25: "K", 46: "N", 48: "M", 32: ","}


class _Aparato(ctypes.Structure):
    _fields_ = [("pagina", w.USHORT), ("uso", w.USHORT), ("opciones", w.DWORD), ("ventana", w.HWND)]


class _Entrada(ctypes.Structure):
    _fields_ = [("tipo", w.DWORD), ("largo", w.DWORD), ("aparato", w.HANDLE), ("extra", w.WPARAM),
                ("codigo", w.USHORT), ("marcas", w.USHORT), ("reservado", w.USHORT), ("vk", w.USHORT), ("mensaje", w.UINT), ("info", w.ULONG)]


class Pulsaciones:
    def __init__(self, avisar, cualquiera=False):
        self._avisar, self._cualquiera = avisar, cualquiera  # cualquiera: acepta otros teclados, para las pruebas
        self._hilo = self._hwnd = None
        self._apretadas = set()
        self._listo = threading.Event()

    @property
    def activas(self):
        return self._hilo is not None and self._hilo.is_alive()

    def activar(self, si):
        if si and not self.activas:
            self._listo.clear()
            self._hilo = threading.Thread(target=self._correr, daemon=True)
            self._hilo.start()
            self._listo.wait(2)
        elif not si and self.activas:
            self._u.PostMessageW(self._hwnd, 0x0010, 0, 0)
            self._hilo.join(2)

    def olvidar(self):
        """Da por sueltas todas las teclas: hace falta cuando Windows pudo no avisar que se soltaron."""
        self._apretadas.clear()

    def _correr(self):
        u = self._u = ctypes.WinDLL("user32", use_last_error=True)
        u.DefWindowProcW.restype, u.DefWindowProcW.argtypes = LRESULT, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.CreateWindowExW.restype = w.HWND
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
        u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.DestroyWindow.argtypes = [w.HWND]
        u.GetRawInputData.argtypes = [w.LPARAM, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT), w.UINT]
        u.GetRawInputDeviceInfoW.argtypes = [w.HANDLE, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT)]
        self._apretadas.clear()
        self._propios = {}
        self._proc = WNDPROC(self._mensaje)
        clase = _Clase(proc=self._proc, nombre="LucesK530Teclas")
        u.RegisterClassW(ctypes.byref(clase))
        self._hwnd = u.CreateWindowExW(0, "LucesK530Teclas", None, 0, 0, 0, 0, 0, w.HWND(-3), None, None, None)
        teclado = _Aparato(1, 6, 0x100, self._hwnd)
        bien = self._hwnd and u.RegisterRawInputDevices(ctypes.byref(teclado), 1, ctypes.sizeof(teclado))
        self._listo.set()
        m = w.MSG()
        while bien and u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            u.DispatchMessageW(ctypes.byref(m))
        u.UnregisterClassW("LucesK530Teclas", None)

    def _mensaje(self, hwnd, msg, wp, lp):
        if msg == 0x00FF:
            self._entrada(lp)
        elif msg == 0x0010:
            fin = _Aparato(1, 6, 0x1, None)  # deja de escuchar
            self._u.RegisterRawInputDevices(ctypes.byref(fin), 1, ctypes.sizeof(fin))
            self._u.DestroyWindow(hwnd)
            return 0
        elif msg == 0x0002:
            self._u.PostQuitMessage(0)
            return 0
        return self._u.DefWindowProcW(hwnd, msg, wp, lp)

    def _es_k530(self, aparato):
        if self._cualquiera:
            return True
        if aparato not in self._propios:
            b, n = ctypes.create_unicode_buffer(400), w.UINT(400)
            self._u.GetRawInputDeviceInfoW(aparato, 0x20000007, b, ctypes.byref(n))
            self._propios[aparato] = "VID_0C45&PID_5004" in b.value.upper()
        return self._propios[aparato]

    def _entrada(self, lp):
        e, n = _Entrada(), w.UINT(ctypes.sizeof(_Entrada))
        leido = self._u.GetRawInputData(lp, 0x10000003, ctypes.byref(e), ctypes.byref(n), 24)
        if leido in (0, 0xFFFFFFFF) or e.tipo != 1 or not self._es_k530(e.aparato):
            return
        nombre, apretada = (_EXTENDIDAS if e.marcas & 2 else _NORMALES).get(e.codigo), not e.marcas & 1
        if nombre and apretada != (nombre in self._apretadas):  # descarta la repetición automática
            (self._apretadas.add if apretada else self._apretadas.discard)(nombre)
            self._avisar(nombre, apretada)
