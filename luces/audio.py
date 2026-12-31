"""Captura lo que suena en la PC (WASAPI loopback) y lo convierte en 14 bandas de 0 a 1."""
import colorsys
import threading
import time
from collections import deque

import numpy as np

BANDAS = 14
F_MIN, F_MAX = 45.0, 14000.0
N_FFT = 4096
RANGO_DB = 38.0        # diferencia entre barra vacía y barra llena
PISO_DB = -72.0        # por debajo de esto se considera silencio
SILENCIO_S = 3.0


class Ataques:
    """Detecta cuándo arranca cada golpe dentro de un rango de frecuencias.

    Mira el sonido cada 10 ms con una ventana corta y busca subidas bruscas, no volumen: así distingue
    el bombo aunque haya un bajo sostenido. El umbral se adapta a lo que viene sonando.
    """

    PISO, MEDIANA, PICO, COMPRESION = 0.04, 1.5, 0.2, 60

    def __init__(self, f_min, f_max, espera):
        self.rango, self.espera = (f_min, f_max), espera

    def configurar(self, sr):
        self.salto = sr // 100
        self.largo = 2048 * max(1, round(sr / 48000))
        # Ventana asimétrica: larga para separar bien los graves, pero cargada hacia lo más nuevo para no demorar.
        caida = self.largo // 6
        self._ventana = np.concatenate((np.hanning(2 * (self.largo - caida))[:self.largo - caida], np.hanning(2 * caida)[caida:]))
        f = np.fft.rfftfreq(self.largo, 1 / sr)
        self._bins = np.flatnonzero((f >= self.rango[0]) & (f <= self.rango[1]))
        self._resto = 0
        self._tope = 1e-7
        self._niveles = deque([np.zeros(self._bins.size)] * 4, maxlen=4)
        self._subidas = deque([0.0] * 150, maxlen=150)
        self._pico = 0.0
        self._desde = 1000

    def procesar(self, x, nuevas):
        """x: últimas muestras; nuevas: cuántas llegaron desde la vez anterior. Devuelve la fuerza de cada golpe."""
        total = self._resto + nuevas
        n, self._resto = total // self.salto, total % self.salto
        n = min(n, (len(x) - self._resto - self.largo) // self.salto)
        golpes = []
        if n <= 0:
            return golpes
        fin = len(x) - self._resto
        tramos = np.stack([x[fin - i * self.salto - self.largo:fin - i * self.salto] for i in range(n - 1, -1, -1)])
        energias = (np.abs(np.fft.rfft(tramos * self._ventana, axis=1)[:, self._bins]) ** 2) / self.largo ** 2
        for e in energias:
            self._tope = max(float(e.max()), self._tope * 0.9985, 1e-7)  # baja a la mitad en unos 5 s
            nivel = np.log1p(self.COMPRESION * e / self._tope) / np.log1p(self.COMPRESION)
            # Cada frecuencia se compara con sus vecinas de 30 ms antes: un bajo sostenido o que se desliza no cuenta.
            antes = self._niveles[-3]
            antes = np.maximum(antes, np.maximum(np.append(antes[1:], 0), np.append(0, antes[:-1])))
            subida = float(np.maximum(0.0, nivel - antes).mean())
            self._niveles.append(nivel)
            self._pico = max(self._pico * 0.997, subida)
            self._desde += 1
            umbral = self.PISO + self.MEDIANA * float(np.median(self._subidas)) + self.PICO * self._pico
            if subida > umbral and self._desde > self.espera:
                golpes.append(min(1.0, 0.55 + subida))
                self._desde = 0
            self._subidas.append(subida)
        return golpes


class Momento:
    """Sigue en qué parte del tema estamos comparando los últimos segundos con lo que venía sonando.

    No sabe si algo es "estrofa" o "coro": detecta que cambió el carácter (energía, graves, brillo, ritmo) y
    recuerda los momentos anteriores, así un coro que vuelve recupera su mismo color.
    """

    COLORES = {"tranquilo": (0.62, 0.72, 0.52), "medio": (0.38, 0.78, 0.47), "intenso": (0.0, 0.90, 0.07)}
    PASO, MINIMO, UMBRAL = 0.25, 6.0, 0.14

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.numero = 0                 # cambia con cada momento nuevo
        self.nombre = "tranquilo"
        self.intensidad = 0.3
        self.tono = 0.62
        self._suma, self._n, self._acum = np.zeros(16), 0, 0.0
        self._corto = self._largo = None
        self._ultimos = deque(maxlen=6)
        self._peso = 0.0
        self._duracion = self._distinto = self._silencio = 0.0
        self._rango = [0.35, 0.55]
        self._recuerdos = []            # [perfil, nombre, tono]
        self._actual = None

    def procesar(self, db, golpe, chispa, dt):
        if db is None or db.max() < PISO_DB:
            self._silencio += dt
            if self._silencio > 1.5 and self._corto is not None:
                self.reiniciar()        # terminó el tema
            return
        self._silencio = 0.0
        self._suma[:14] += np.clip((db + 78) / 66, 0, 1)
        self._suma[14] += golpe * 0.06 / dt
        self._suma[15] += chispa * 0.02 / dt
        self._n += 1
        self._acum += dt
        if self._acum < self.PASO:
            return
        v, paso = self._suma / self._n, self._acum
        self._suma, self._n, self._acum = np.zeros(16), 0, 0.0
        if self._corto is None:
            self._corto = v
        self._corto = self._corto + (v - self._corto) * (1 - np.exp(-paso / 1.6))
        self._ultimos.append(v)
        energia = float(self._corto[:14].mean() * 0.7 + self._corto[8:14].mean() * 0.2 + min(1, self._corto[14:].sum()) * 0.1)
        self._rango[0] += (energia - self._rango[0]) * (0.2 if energia < self._rango[0] else 0.002)
        self._rango[1] += (energia - self._rango[1]) * (0.2 if energia > self._rango[1] else 0.002)
        ancho = max(0.12, self._rango[1] - self._rango[0])
        self.intensidad += (min(1.0, max(0.0, (energia - self._rango[0]) / ancho)) - self.intensidad) * 0.35
        self._duracion += paso
        if self._largo is None:
            if self._duracion >= 2.5:   # recién ahí hay con qué comparar
                self._abrir()
            return
        if self._duracion < 6.0:
            self._reconocer()
        distancia = self._distancia(self._corto, self._largo)
        self._distinto = self._distinto + paso if distancia > self.UMBRAL else 0.0
        if self._distinto >= 1.0 and self._duracion >= self.MINIMO:
            self._abrir()
        elif distancia < self.UMBRAL * 0.7:  # el momento actual se va conociendo mejor
            self._peso = min(self._peso + paso, 20.0)
            self._largo += (self._corto - self._largo) * (paso / max(4.0, self._peso))

    @staticmethod
    def _distancia(a, b):
        return float(np.sqrt(((a - b) ** 2).mean()))

    def _abrir(self):
        self._largo, self._peso = np.mean(self._ultimos, axis=0), 1.0
        self._duracion = self._distinto = 0.0
        self.numero += 1
        self._actual = None
        if not self._reconocer():
            nombre = "tranquilo" if self.intensidad < 0.36 else "medio" if self.intensidad < 0.68 else "intenso"
            usados = [r[2] for r in self._recuerdos]
            opciones = self.COLORES[nombre]
            libres = [t for t in opciones if t not in usados] or [t for t in opciones if t != self.tono]
            self._usar([self._largo, nombre, libres[0]])
            self._recuerdos = self._recuerdos[-5:] + [self._actual]

    def _usar(self, recuerdo):
        self._actual = recuerdo
        self.nombre, self.tono = recuerdo[1], recuerdo[2]

    def _reconocer(self):
        """¿Este momento ya sonó antes? Entonces vuelve con su color."""
        otros = [r for r in self._recuerdos if r is not self._actual]
        if not otros:
            return False
        parecido = min(otros, key=lambda r: self._distancia(r[0], self._largo))
        if self._distancia(parecido[0], self._largo) > self.UMBRAL * 0.75:
            return False
        if self._actual is not None:    # se había tomado por nuevo
            self._recuerdos = [r for r in self._recuerdos if r is not self._actual]
        parecido[0] = self._largo       # comparte el perfil: se sigue afinando mientras dura
        self._usar(parecido)
        return True


class Analizador:
    """Cálculo puro, sin dispositivo de audio: se puede probar con señales sintéticas."""

    def __init__(self, sr=48000, sensibilidad=1.0):
        self.sensibilidad = sensibilidad
        self.bandas = np.zeros(BANDAS)
        self.picos = np.zeros(BANDAS)
        self._pico_t = np.zeros(BANDAS)
        self._ref = -30.0
        self.golpe = 0.0            # de 0 a 1, salta con cada golpe de graves y se apaga solo
        self.golpes = 0             # cuántos golpes hubo: comparar con el valor anterior para detectar uno nuevo
        self.chispas = 0            # lo mismo para los agudos (platillos)
        self.periodo = None         # segundos entre golpes, si hay un ritmo claro
        self.izq = self.der = 0.0   # volumen de cada lado, de 0 a 1
        self.onda = np.zeros(60)    # forma de onda, de -1 a 1
        self._t = 0.0
        self._t_golpe = -1.0
        self._intervalos = deque(maxlen=8)
        self._graves, self._platillos = Ataques(35, 130, 11), Ataques(5000, 13000, 9)
        self.momento = Momento()
        self.fondo = (0.0, 0.0, 0.0)  # color de fondo según el momento del tema, ya suavizado
        self._ref_lados, self._ref_onda = -30.0, 0.05
        self.configurar(sr)

    def configurar(self, sr):
        self.sr = sr
        self._graves.configurar(sr)
        self._platillos.configurar(sr)
        self._ventana = np.hanning(N_FFT)
        self._norma = 2.0 / self._ventana.sum()
        bordes = np.geomspace(F_MIN, min(F_MAX, sr * 0.45), BANDAS + 1)
        self.centros = np.sqrt(bordes[:-1] * bordes[1:])
        frec = np.fft.rfftfreq(N_FFT, 1.0 / sr)
        ancho = frec[1]
        pesos = np.zeros((BANDAS, frec.size))
        for i in range(BANDAS):
            a, b = bordes[i], bordes[i + 1]
            # Las bandas graves son más angostas que un bin: se ponderan por superposición.
            pesos[i] = np.clip(np.minimum(frec + ancho / 2, b) - np.maximum(frec - ancho / 2, a), 0, None) / ancho
        self._pesos = pesos
        # La música tiene menos energía en agudos: 3 dB más por octava para equilibrar.
        self._inclinacion = 3.0 * np.log2(self.centros / 1000.0)

    def procesar(self, muestras, dt, estereo=None, nuevas=None):
        """muestras: las últimas N_FFT muestras mono, o None si no hay audio. estereo: las mismas, en dos columnas.
        nuevas: cuántas llegaron desde la llamada anterior (si no se sabe, se calcula con dt)."""
        self._t += dt
        db_momento, golpes, chispas = None, [], []
        objetivo = np.zeros(BANDAS)
        if muestras is not None:
            espectro = (np.abs(np.fft.rfft(muestras * self._ventana)) * self._norma) ** 2
            db = 10 * np.log10(self._pesos @ espectro + 1e-12)
            nuevas = int(dt * self.sr) if nuevas is None else nuevas
            if db.max() > PISO_DB:
                db_momento = db + self._inclinacion
                golpes = self._graves.procesar(muestras, nuevas)
                chispas = self._platillos.procesar(muestras, nuevas)
                db = db + self._inclinacion
                # Ganancia automática: sube rápido, baja despacio.
                tope = float(db.max())
                k = 0.25 if tope > self._ref else 1 - np.exp(-dt / 6.0)
                self._ref = max(self._ref + (tope - self._ref) * k, -60.0)
                piso = self._ref + 2.0 - RANGO_DB
                objetivo = np.clip((db - piso) / RANGO_DB * self.sensibilidad, 0, 1)
        sube = objetivo > self.bandas
        k = np.where(sube, 1 - np.exp(-dt / 0.012), 1 - np.exp(-dt / 0.11))
        self.bandas = self.bandas + (objetivo - self.bandas) * k
        self.bandas[self.bandas < 0.004] = 0
        # Picos: quedan 0,35 s arriba y después caen.
        nuevo = self.bandas >= self.picos
        self._pico_t = np.where(nuevo, 0.35, self._pico_t - dt)
        self.picos = np.where(nuevo, self.bandas, np.where(self._pico_t > 0, self.picos, np.maximum(self.picos - 1.6 * dt, self.bandas)))
        self.golpe *= float(np.exp(-dt / 0.14))
        for fuerza in golpes:
            intervalo = self._t - self._t_golpe
            if 0.25 < intervalo < 1.3:
                self._intervalos.append(intervalo)
            self.golpes += 1
            self._t_golpe = self._t
            self.golpe = max(self.golpe, fuerza)
        self.chispas += len(chispas)
        if self._t - self._t_golpe > 3:
            self._intervalos.clear()
        self.periodo = float(np.median(self._intervalos)) if len(self._intervalos) >= 4 else None
        self.momento.procesar(db_momento, len(golpes), len(chispas), dt)
        tono = colorsys.hsv_to_rgb(self.momento.tono, 1.0, 0.7 + 0.3 * self.momento.intensidad)
        k = 1 - float(np.exp(-dt / 0.6))
        self.fondo = tuple(f + (c - f) * k for f, c in zip(self.fondo, tono))
        self._lados_y_onda(muestras, estereo, dt)
        return self.bandas

    def _lados_y_onda(self, muestras, estereo, dt):
        baja = float(np.exp(-dt / 0.18))
        if muestras is None:
            self.izq, self.der, self.onda = self.izq * baja, self.der * baja, self.onda * baja
            return
        lados = estereo if estereo is not None else np.column_stack((muestras, muestras))
        db = 20 * np.log10(np.sqrt((lados[-1600:] ** 2).mean(axis=0)) + 1e-6)
        tope = float(db.max())
        self._ref_lados = max(self._ref_lados + (tope - self._ref_lados) * (0.2 if tope > self._ref_lados else 1 - np.exp(-dt / 6)), -60.0)
        nivel = np.clip((db - self._ref_lados + 22) / 24 * self.sensibilidad, 0, 1)
        self.izq, self.der = max(self.izq * baja, float(nivel[0])), max(self.der * baja, float(nivel[1]))
        # La onda arranca siempre en un cruce por cero hacia arriba, para que se quede quieta en pantalla.
        largo = self.sr // 50
        tramo = muestras[-2 * largo:]
        cruces = np.flatnonzero((tramo[:largo - 1] <= 0) & (tramo[1:largo] > 0))
        inicio = int(cruces[0]) if cruces.size else 0
        x = tramo[inicio:inicio + largo]
        pico = float(np.abs(x).max())
        self._ref_onda = max(pico, self._ref_onda * float(np.exp(-dt / 3)), 1e-3)
        self.onda = np.interp(np.linspace(0, x.size - 1, 60), np.arange(x.size), x) / self._ref_onda

    @property
    def energia(self):
        return float(self.bandas.mean())

    @property
    def graves(self):
        return float(self.bandas[:4].mean())

    @property
    def medios(self):
        return float(self.bandas[4:9].mean())

    @property
    def agudos(self):
        return float(self.bandas[9:].mean())


class Captura:
    """Escucha una salida de audio: la elegida por nombre o, si está vacía, la predeterminada de Windows."""

    def __init__(self, elegida=""):
        self.elegida = elegida
        self.salidas = []        # nombres disponibles la última vez que se abrió
        self.falta = False       # la elegida no está conectada y se escucha la predeterminada
        self._reabrir = threading.Event()
        self._lista = threading.Event()
        self._buf = np.zeros((N_FFT, 2), np.float32)
        self._lock = threading.Lock()
        self._ultimo_dato = 0.0
        self._ultimo_sonido = 0.0
        self.total = 0           # muestras recibidas desde que arrancó
        self._cerrar = threading.Event()
        self.sr = 48000
        self.nombre = "(sin salida de audio)"
        self.error = None
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()

    def _bucle(self):
        import pyaudiowpatch as pa
        while not self._cerrar.is_set():
            p = flujo = None
            self._reabrir.clear()
            try:
                p = pa.PyAudio()
                aparatos = {d["name"].replace(" [Loopback]", ""): d for d in p.get_loopback_device_info_generator()}
                self.salidas = list(aparatos)
                elegida = self.elegida
                self.falta = bool(elegida) and elegida not in aparatos
                d = aparatos.get(elegida) or p.get_default_wasapi_loopback()
                with self._lock:  # que no quede sonido de la salida anterior
                    self._buf = np.zeros((N_FFT, 2), np.float32)
                    self._ultimo_dato = 0.0
                canales, self.sr = d["maxInputChannels"], int(d["defaultSampleRate"])
                self.nombre = d["name"].replace(" [Loopback]", "")

                def llega(datos, n, _t, _s, canales=canales):
                    x = np.frombuffer(datos, np.float32).reshape(-1, canales)[-N_FFT:]
                    x = x[:, :2] if canales >= 2 else np.repeat(x, 2, axis=1)
                    ahora = time.monotonic()
                    with self._lock:
                        self._buf = np.concatenate((self._buf[len(x):], x))
                        self._ultimo_dato = ahora
                        self.total += len(x)
                        if x.size and float(np.abs(x).max()) > 2e-4:
                            self._ultimo_sonido = ahora
                    return None, pa.paContinue

                flujo = p.open(format=pa.paFloat32, channels=canales, rate=self.sr, input=True,
                               input_device_index=d["index"], frames_per_buffer=self.sr // 100, stream_callback=llega)
                self.error = None
                self._lista.set()
                abierto = time.monotonic()
                # Windows no manda datos en silencio. Si pasa un rato, se reabre por si cambió la salida.
                while not self._reabrir.wait(0.25):
                    if time.monotonic() - max(self._ultimo_dato, abierto) > 4 or not flujo.is_active():
                        break
            except Exception as e:  # sin placa, dispositivo desconectado, etc.
                self.error = str(e)
                self._lista.set()
                self._reabrir.wait(2)
            finally:
                try:
                    if flujo:
                        flujo.close()
                finally:
                    if p:
                        p.terminate()

    def elegir(self, nombre):
        """nombre: una de .salidas, o "" para seguir a la predeterminada de Windows."""
        self.elegida = nombre
        self._reabrir.set()

    def listar(self, espera=1.0):
        """Vuelve a mirar qué salidas hay. La lista solo se renueva al reabrir la captura."""
        self._lista.clear()
        self._reabrir.set()
        self._lista.wait(espera)
        return list(self.salidas)

    def ultimas(self):
        """Las últimas muestras en estéreo, o None si no está sonando nada."""
        with self._lock:
            return self._buf if time.monotonic() - self._ultimo_dato < 0.08 else None

    @property
    def silencio(self):
        """Segundos desde que sonó algo por última vez."""
        return time.monotonic() - self._ultimo_sonido

    @property
    def sonando(self):
        return self.silencio < SILENCIO_S

    def cerrar(self):
        self._cerrar.set()
        self._reabrir.set()
        self._hilo.join(3)
