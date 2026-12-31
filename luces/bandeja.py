"""Ícono junto al reloj de Windows, con su menú. Corre en un hilo propio y avisa por una cola."""
import ctypes
import queue
import threading
from ctypes import wintypes as w

CLASE = "LucesK530Bandeja"
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
WM_ICONO = 0x8001
AGREGAR, MODIFICAR, QUITAR = 0, 1, 2


class _Clase(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("proc", WNDPROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("inst", w.HINSTANCE), ("icono", w.HICON),
                ("cursor", w.HANDLE), ("fondo", w.HBRUSH), ("menu", w.LPCWSTR), ("nombre", w.LPCWSTR)]


class _Icono(ctypes.Structure):
    _fields_ = [("largo", w.DWORD), ("hwnd", w.HWND), ("id", w.UINT), ("partes", w.UINT), ("mensaje", w.UINT), ("icono", w.HICON),
                ("ayuda", w.WCHAR * 128), ("estado", w.DWORD), ("mascara", w.DWORD), ("texto", w.WCHAR * 256), ("version", w.UINT),
                ("titulo", w.WCHAR * 64), ("tipo", w.DWORD), ("guid", ctypes.c_ubyte * 16), ("grande", w.HICON)]


def _funciones():
    u, s, k = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("shell32"), ctypes.WinDLL("kernel32")
    for f, r, a in ((u.DefWindowProcW, LRESULT, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]),
                    (u.CreateWindowExW, w.HWND, [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]),
                    (u.FindWindowW, w.HWND, [w.LPCWSTR, w.LPCWSTR]), (u.PostMessageW, w.BOOL, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]),
                    (u.LoadImageW, w.HANDLE, [w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT]),
                    (u.RegisterClassW, w.ATOM, [ctypes.POINTER(_Clase)]), (u.RegisterWindowMessageW, w.UINT, [w.LPCWSTR]),
                    (u.CreatePopupMenu, w.HMENU, []), (u.DestroyMenu, w.BOOL, [w.HMENU]), (u.DestroyWindow, w.BOOL, [w.HWND]),
                    (u.AppendMenuW, w.BOOL, [w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR]), (u.SetForegroundWindow, w.BOOL, [w.HWND]),
                    (u.SetMenuDefaultItem, w.BOOL, [w.HMENU, w.UINT, w.UINT]), (u.SetTimer, ctypes.c_size_t, [w.HWND, ctypes.c_size_t, w.UINT, w.LPVOID]),
                    (u.KillTimer, w.BOOL, [w.HWND, ctypes.c_size_t]),
                    (u.TrackPopupMenu, ctypes.c_int, [w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID]),
                    (s.Shell_NotifyIconW, w.BOOL, [w.DWORD, ctypes.POINTER(_Icono)]), (k.GetModuleHandleW, w.HMODULE, [w.LPCWSTR])):
        f.restype, f.argtypes = r, a
    return u, s, k


def avisar_a_la_abierta(que):
    """Le pide "abrir" o "salir" a la copia que ya está corriendo. Devuelve False si no hay ninguna."""
    u, _, _ = _funciones()
    ventana = u.FindWindowW(CLASE, None)
    if ventana:
        u.AllowSetForegroundWindow(-1)
        u.PostMessageW(ventana, u.RegisterWindowMessageW("LucesK530_" + que), 0, 0)
    return bool(ventana)


class Bandeja:
    """armar_menu() devuelve una lista de (texto, acción, marcado), (texto, [submenú]) o None para una línea.

    Las acciones y los avisos "abrir" y "salir" quedan en .pedidos: los atiende el hilo de la ventana.
    """

    def __init__(self, icono, ayuda, armar_menu):
        self.pedidos = queue.Queue()
        self.visible = False
        self._ruta, self._ayuda, self._armar = icono, ayuda, armar_menu
        self._listo = threading.Event()
        self._hwnd = None
        self._hilo = threading.Thread(target=self._correr, daemon=True)
        self._hilo.start()
        self._listo.wait(3)

    def _datos(self, partes=0x1 | 0x2 | 0x4):
        d = _Icono()
        d.largo, d.hwnd, d.id, d.partes, d.mensaje, d.icono, d.ayuda = ctypes.sizeof(d), self._hwnd, 1, partes, WM_ICONO, self._icono, self._ayuda[:127]
        return d

    def _poner(self):
        self.visible = bool(self._s.Shell_NotifyIconW(AGREGAR, ctypes.byref(self._datos())) or self._s.Shell_NotifyIconW(MODIFICAR, ctypes.byref(self._datos())))
        # Al arrancar Windows la barra puede no estar lista: se reintenta hasta que aparezca.
        if self.visible:
            self._u.KillTimer(self._hwnd, 1)
        else:
            self._u.SetTimer(self._hwnd, 1, 2000, None)

    def _correr(self):
        self._u, self._s, k = _funciones()
        u = self._u
        self._proc = WNDPROC(self._mensaje)
        self._msg = {u.RegisterWindowMessageW("LucesK530_" + q): q for q in ("abrir", "salir")}
        self._msg[u.RegisterWindowMessageW("TaskbarCreated")] = "barra"
        inst = k.GetModuleHandleW(None)
        clase = _Clase(proc=self._proc, inst=inst, nombre=CLASE)
        u.RegisterClassW(ctypes.byref(clase))
        lado = u.GetSystemMetrics(49) or 16
        self._icono = u.LoadImageW(None, self._ruta, 1, lado, lado, 0x10)
        self._hwnd = u.CreateWindowExW(0, CLASE, "Luces K530 (ícono)", 0, 0, 0, 0, 0, None, None, inst, None)
        if self._hwnd:
            self._poner()
        self._listo.set()
        m = w.MSG()
        while self._hwnd and u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            u.TranslateMessage(ctypes.byref(m))
            u.DispatchMessageW(ctypes.byref(m))

    def _mensaje(self, hwnd, msg, wp, lp):
        if msg == WM_ICONO:
            if lp in (0x0202, 0x0405):  # clic, o clic en el aviso
                self.pedidos.put("abrir")
            elif lp == 0x0205:
                self._menu()
            return 0
        if msg == 0x0113:
            self._poner()
            return 0
        if msg == 0x0010:  # WM_CLOSE: lo manda cerrar()
            self._s.Shell_NotifyIconW(QUITAR, ctypes.byref(self._datos()))
            self._u.DestroyWindow(hwnd)
            return 0
        if msg == 0x0002:
            self._u.PostQuitMessage(0)
            return 0
        pedido = getattr(self, "_msg", {}).get(msg)
        if pedido == "barra":  # se reinició el Explorador
            self._poner()
        elif pedido:
            self.pedidos.put(pedido)
        return self._u.DefWindowProcW(hwnd, msg, wp, lp)

    def armar(self, lista, acciones):
        menu = self._u.CreatePopupMenu()
        for item in lista:
            if item is None:
                self._u.AppendMenuW(menu, 0x800, 0, None)
            elif isinstance(item[1], list):
                self._u.AppendMenuW(menu, 0x10, self.armar(item[1], acciones), item[0])
            else:
                acciones.append(item[1])
                self._u.AppendMenuW(menu, 0x8 if item[2] else 0, len(acciones), item[0].replace("&", "&&"))
        return menu

    def _menu(self):
        u, acciones, p = self._u, [], w.POINT()
        menu = self.armar(self._armar(), acciones)
        u.SetMenuDefaultItem(menu, 1, 0)
        u.GetCursorPos(ctypes.byref(p))
        u.SetForegroundWindow(self._hwnd)  # sin esto el menú no se cierra al hacer clic afuera
        elegido = u.TrackPopupMenu(menu, 0x100 | 0x80 | 0x2, p.x, p.y, 0, self._hwnd, None)
        u.PostMessageW(self._hwnd, 0, 0, 0)
        u.DestroyMenu(menu)
        if elegido:
            self.pedidos.put(acciones[elegido - 1])

    @property
    def viva(self):
        """Está atendiendo, aunque la barra de Windows todavía no haya mostrado el ícono."""
        return bool(self._hwnd) and self._hilo.is_alive()

    def ayuda(self, texto):
        if texto != self._ayuda:
            self._ayuda = texto
            if self.visible:
                self._s.Shell_NotifyIconW(MODIFICAR, ctypes.byref(self._datos()))

    def aviso(self, titulo, texto):
        d = self._datos(0x1 | 0x2 | 0x4 | 0x10)
        d.titulo, d.texto, d.tipo = titulo[:63], texto[:255], 0x4 | 0x20
        d.grande = self._icono
        self._s.Shell_NotifyIconW(MODIFICAR, ctypes.byref(d))

    def cerrar(self):
        if self._hwnd:
            self._u.PostMessageW(self._hwnd, 0x0010, 0, 0)
            self._hilo.join(2)
