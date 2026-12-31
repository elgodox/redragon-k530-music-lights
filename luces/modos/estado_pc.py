import ctypes
import shutil
import threading
import time
from ctypes import wintypes

from utiles import *

NOMBRE = "Estado de la PC"
DESCRIPCION = ("Números: procesador. QWERTY: placa de video. ASDF: memoria RAM. ZXCV: memoria de video (o disco ocupado, si la placa no es NVIDIA). "
               "Abajo: batería, en notebooks. Verde es tranquilo, rojo es exigido.")


class _Memoria(ctypes.Structure):
    _fields_ = [("largo", wintypes.DWORD), ("carga", wintypes.DWORD)] + [(f"x{i}", ctypes.c_ulonglong) for i in range(7)]


class _Energia(ctypes.Structure):
    _fields_ = [("ac", ctypes.c_ubyte), ("estado", ctypes.c_ubyte), ("carga", ctypes.c_ubyte), ("x", ctypes.c_ubyte), ("a", wintypes.DWORD), ("b", wintypes.DWORD)]


class _Nvidia:
    """Uso y memoria de la placa, con la biblioteca que instala el driver de NVIDIA."""

    def __init__(self):
        self.n, self.placa = ctypes.WinDLL("nvml.dll"), ctypes.c_void_p()
        if self.n.nvmlInit_v2() or self.n.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(self.placa)):
            raise OSError("la placa NVIDIA no responde")

    def leer(self):
        uso, memoria = (ctypes.c_uint * 2)(), (ctypes.c_ulonglong * 3)()
        if self.n.nvmlDeviceGetUtilizationRates(self.placa, uso) or self.n.nvmlDeviceGetMemoryInfo(self.placa, memoria):
            raise OSError("la placa NVIDIA dejó de responder")
        return uso[0] / 100, memoria[2] / memoria[0]


class _Valor(ctypes.Structure):
    _fields_ = [("nombre", ctypes.c_void_p), ("estado", wintypes.DWORD), ("valor", ctypes.c_double)]


class _OtraPlaca:
    """Uso de cualquier placa (AMD, Intel) con los contadores de rendimiento de Windows. No informan la memoria total."""

    def __init__(self):
        self.p, self.consulta, self.contador = ctypes.WinDLL("pdh"), ctypes.c_void_p(), ctypes.c_void_p()
        self.p.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p]
        self.p.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
        self.p.PdhGetFormattedCounterArrayW.argtypes = [ctypes.c_void_p, wintypes.DWORD] + [ctypes.c_void_p] * 3
        if self.p.PdhOpenQueryW(None, None, ctypes.byref(self.consulta)) or self.p.PdhAddEnglishCounterW(
                self.consulta, r"\GPU Engine(*engtype_3D)\Utilization Percentage", None, ctypes.byref(self.contador)):
            raise OSError("sin contadores de placa de video")
        self.p.PdhCollectQueryData(self.consulta)

    def leer(self):
        self.p.PdhCollectQueryData(self.consulta)
        largo, cuantos = wintypes.DWORD(0), wintypes.DWORD(0)
        self.p.PdhGetFormattedCounterArrayW(self.contador, 0x200, ctypes.byref(largo), ctypes.byref(cuantos), None)
        if not largo.value:
            return 0.0, None
        datos = ctypes.create_string_buffer(largo.value)
        if self.p.PdhGetFormattedCounterArrayW(self.contador, 0x200, ctypes.byref(largo), ctypes.byref(cuantos), datos):
            return 0.0, None
        valores = ctypes.cast(datos, ctypes.POINTER(_Valor))
        return min(1.0, sum(valores[i].valor for i in range(cuantos.value) if valores[i].estado in (0, 1)) / 100), None


class Modo:
    def __init__(self):
        self.valores, self.visto, self.cuarta, self.pedido, self.hilo = [0.0] * 5, [0.0] * 5, "Video", time.monotonic(), None

    @staticmethod
    def _tiempos():
        q = [ctypes.c_ulonglong() for _ in range(3)]
        ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref, q))
        return [v.value for v in q]

    def _medir(self):
        # En un hilo aparte, para que una lectura lenta no trabe las luces. Se apaga solo al cambiar de modo.
        placa = None
        for tipo in (_Nvidia, _OtraPlaca):
            try:
                placa = tipo()
                break
            except (OSError, AttributeError):
                continue
        antes = self._tiempos()
        while time.monotonic() - self.pedido < 2:
            time.sleep(0.6 if any(self.valores) else 0.15)
            ahora = self._tiempos()
            libre, nucleo, usuario = (b - a for a, b in zip(antes, ahora))
            antes, total = ahora, nucleo + usuario
            m, e = _Memoria(), _Energia()
            m.largo = ctypes.sizeof(m)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(e))
            try:
                video, memoria = placa.leer() if placa else (0.0, None)
            except OSError:
                placa, video, memoria = None, 0.0, None
            if memoria is None:
                d = shutil.disk_usage("C:\\")
                self.cuarta, memoria = "Disco", d.used / d.total
            bateria = e.carga / 100 if e.carga <= 100 and not e.estado & 128 else 0
            self.valores = [1 - libre / total if total else 0, video, m.carga / 100, memoria, bateria]

    def estado(self):
        partes = [f"{n} {round(v * 100)}%" for n, v in zip(("CPU", "GPU", "RAM", self.cuarta), self.valores)]
        return "   ".join(partes + ([f"Batería {round(self.valores[4] * 100)}%"] if self.valores[4] else []))

    def cuadro(self, t, teclas, audio):
        self.pedido = time.monotonic()
        if self.hilo is None or not self.hilo.is_alive():
            self.hilo = threading.Thread(target=self._medir, daemon=True)
            self.hilo.start()
        self.visto = [v + (n - v) * 0.12 for v, n in zip(self.visto, self.valores)]
        sal = []
        for k in teclas:
            v = self.visto[k.fila]
            x, _, w = k.rect
            escala = [(1, 0, 0), (1, 0.7, 0), (0, 0.6, 1)] if k.fila == 4 else [(0, 1, 0.3), (0.3, 1, 0), (1, 0.7, 0), (1, 0, 0)]
            vacia = 0 if k.fila == 4 and not self.valores[4] else 0.03
            sal.append(escalar(rampa(v, escala), vacia + 0.97 * limitar((v * 15 - x) / w)))
        return sal
