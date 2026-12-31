"""Arma los cuadros de luces y se los manda al teclado. Los modos y juegos son archivos .py que se cargan solos."""
import importlib.util
import json
import math
import os
import random
import threading
import time
from collections import deque
from colorsys import hsv_to_rgb

import rutas
from actividad import Actividad
from apagados import EFECTOS
from audio import Analizador, Captura
from eq import eq_tecla
from pulsaciones import Pulsaciones
from sesion import Sesion
from teclado import CMD_SOLTAR, Teclado, _b, cargar_teclas, paquete_eq, paquete_estilo, paquetes_pixeles

ECUALIZADOR, PINTADO = "Ecualizador", "Pintado a mano"
MUSICA, UNICOS, TACTO, JUEGOS, PROPIOS = "musica", "unicos", "tacto", "juegos", "propios"
LEDS = 63
FPS_EQ, FPS_PIXELES, FPS_CALMA, FPS_PAUSA = 60, 40, 25, 10
FIJA, ONDA, NADA = range(3)
SILENCIO = ["Luz fija", "Onda suave", "Nada"]


class Ficha:
    """Un modo o juego cargado desde un archivo."""

    def __init__(self, ruta, grupo):
        self.ruta, self.fecha = ruta, os.stat(ruta).st_mtime_ns
        self.nombre, self.grupo, self.descripcion = os.path.basename(ruta)[:-3], grupo, ""
        self.modulo = self.error = self.clase = None
        try:
            spec = importlib.util.spec_from_file_location(f"{grupo}_{self.nombre}", ruta)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            self.modulo, self.nombre = m, str(getattr(m, "NOMBRE", self.nombre))
            self.descripcion = str(getattr(m, "DESCRIPCION", ""))
            if grupo != PROPIOS:
                self.grupo = getattr(m, "GRUPO", grupo)
            self.clase = getattr(m, "Modo", None)
            if self.clase is None and not hasattr(m, "cuadro"):
                raise AttributeError("falta la función cuadro(t, teclas, audio)")
        except Exception as e:  # el código de un modo propio lo escribe el usuario
            self.error = f"{os.path.basename(ruta)}: {type(e).__name__}: {e}"

    @property
    def es_juego(self):
        return self.grupo == JUEGOS

    @property
    def usa_teclas(self):
        """Reacciona a lo que se escribe en cualquier ventana. Los juegos no: leen las de la suya."""
        return not self.es_juego and hasattr(self.clase, "tecla")

    @property
    def usa_texto(self):
        return hasattr(self.modulo, "TEXTO")


class Motor:
    def __init__(self, captura=None, teclado=None):
        rutas.preparar()
        self.teclas = cargar_teclas()
        self._lugares = {k.nombre: (k.x * 15, k.fila) for k in self.teclas}
        self.cfg = {"modo": ECUALIZADOR, "estilo": 0, "tono": 150, "saturacion": 255, "picos": True, "fondo": 45, "fondo_tema": True,
                    "sensibilidad": 1.0, "salida": "", "en_silencio": FIJA, "apagado": {}, "al_bloquear": True, "actualizar": True, "tacto_varios": True, "tacto_tono": 150, "tacto_fondo": 12, "tacto_velocidad": 1.0,
                    "texto": "HOLA! ♥", "records": {}, "pintado": {}}
        viejo = None
        try:
            with open(rutas.CONFIG, encoding="utf8") as f:
                leida = json.load(f)
            if "fondo_tema" not in leida and not leida.get("fondo"):
                leida.pop("fondo", None)  # config de la primera versión, sin fondo según el tema
            viejo = leida.pop("silencio", None)  # hasta la 2.5 el apagado de los modos de música venía en esta opción
            self.cfg.update(leida)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as e:
            print("config.json ilegible, uso valores iniciales:", e)
        self.captura = captura or Captura(self.cfg["salida"])
        self.audio = Analizador(self.captura.sr)
        self.teclado = teclado or Teclado()
        self.colores = [(0.0, 0.0, 0.0)] * len(self.teclas)  # lo que muestra la vista previa
        self.error_modo = None
        self.pausado = False      # con las luces en pausa el teclado usa su propio modo
        self.con_foco = True      # los juegos se pausan si la ventana no está al frente
        self.eventos = deque()    # teclas apretadas para el juego o el modo, en orden
        self.pulsaciones = Pulsaciones(self.apretar)
        self._bajas = set()       # las que el modo cree apretadas
        self.sesion, self._tapado = Sesion(), False
        self.bloqueado = False    # Windows está en la pantalla de bloqueo
        self._ultimo_toque, self._origen = time.monotonic(), (7.5, 2)
        self._avance, self._vuelta, self._probar_hasta = 0.0, 1.0, 0.0  # cuánto lleva apagándose y volviendo
        self._visto, self._azar, self._oscuro = [], [], False
        self.fps = 0.0
        self.fichas = {}
        self._modo_previo = None
        self._guardado = json.dumps(self.cfg, sort_keys=True)
        self._activa = self._instancia = None
        self.actividad = Actividad()
        self._calma, self._luz, self._t_calma = 1.0, 1.0, 0.0  # cuánto silencio hay y cuán prendida está su luz
        self._presencia = 0.0     # el fondo del tema aparece y se va de a poco con la música
        self._t_modo = 0.0
        self.buscar_modos()
        if viejo in (1, 2):  # había elegido que no se apagara
            for n in self.nombres(MUSICA):
                self.ajustar_apagado(n, activo=False)
        if viejo in (2, 3):
            self.cfg["en_silencio"] = {2: ONDA, 3: NADA}[viejo]
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._bucle, daemon=True)

    # ----- modos -----
    def buscar_modos(self):
        """Carga los .py de cada carpeta y vuelve a cargar los que cambiaron."""
        vistos = {}
        for carpeta, grupo in ((rutas.MODOS, UNICOS), (rutas.TACTO, TACTO), (rutas.JUEGOS, JUEGOS), (rutas.MODOS_PROPIOS, PROPIOS)):
            for archivo in sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else ():
                ruta = os.path.join(carpeta, archivo)
                if not archivo.endswith(".py") or archivo.startswith("_"):
                    continue
                previa = self.fichas.get(ruta)
                try:
                    vistos[ruta] = previa if previa and previa.fecha == os.stat(ruta).st_mtime_ns else Ficha(ruta, grupo)
                except OSError:  # lo borraron o lo están guardando en este momento
                    continue
        self.fichas = vistos

    def nombres(self, grupo=None):
        propios = {MUSICA: [ECUALIZADOR], UNICOS: [PINTADO]}
        base = propios.get(grupo, []) if grupo else [ECUALIZADOR, PINTADO]
        return base + sorted((f.nombre for f in self.fichas.values() if grupo in (None, f.grupo)), key=str.lower)

    def ficha(self, nombre):
        return next((f for f in self.fichas.values() if f.nombre == nombre), None)

    def grupo_de(self, nombre):
        f = self.ficha(nombre)
        return f.grupo if f else UNICOS if nombre == PINTADO else MUSICA

    def reiniciar(self):
        self._activa = None

    def apretar(self, nombre, apretada=True):
        self.eventos.append((nombre, apretada))

    def record(self, nombre):
        return self.cfg["records"].get(nombre)

    def estado_juego(self):
        j, f = self._instancia, self._activa
        if not (f and hasattr(j, "estado")):
            return ""
        try:
            return j.estado()
        except Exception as e:
            return f"{type(e).__name__}: {e}"

    def _anotar_record(self, ficha, juego):
        puntos, mejor = juego.puntos, self.record(ficha.nombre)
        if juego.menos_es_mejor:
            nuevo = juego.terminado and juego.gano and (mejor is None or puntos < mejor)
        else:
            nuevo = puntos > (mejor or 0)
        if nuevo:
            self.cfg["records"][ficha.nombre] = puntos

    # ----- cuadros -----
    def con_fondo(self, colores, dt):
        """Suma por debajo el color del momento del tema."""
        meta = 1.0 if self.captura.sonando else 0.0
        self._presencia += (meta - self._presencia) * min(1.0, dt / 0.5)
        k = self.cfg["fondo"] / 255 * self._presencia * (0.75 + 0.45 * self.audio.golpe)
        r, g, b = (x * k for x in self.audio.fondo)
        return [(max(c[0], r), max(c[1], g), max(c[2], b)) for c in colores]

    # ----- apagado por falta de uso -----
    def apagado_de(self, modo):
        """El ajuste de apagado de un modo: el elegido, o el que trae de fábrica."""
        f, grupo = self.ficha(modo), self.grupo_de(modo)
        propio = getattr(f.modulo, "SE_APAGA", None) if f else None
        base = {"activo": bool(propio) or grupo == MUSICA, "efecto": propio or "Desvanecer", "espera": 10.0, "dura": 1.8}
        base.update(self.cfg["apagado"].get(modo, {}))
        if grupo == JUEGOS:
            base["activo"] = False  # solo se apagan al bloquear Windows
        if base["efecto"] not in EFECTOS:
            base["efecto"] = "Desvanecer"
        return base

    def ajustar_apagado(self, modo, **cambios):
        self.cfg["apagado"][modo] = {**self.apagado_de(modo), **cambios}

    def apagado_en_todos(self, modo):
        for n in self.nombres():
            if self.grupo_de(n) != JUEGOS:
                self.cfg["apagado"][n] = dict(self.apagado_de(modo))

    def probar_apagado(self):
        """Muestra el efecto ahora mismo, sin esperar."""
        self._avance = 0.0
        self._probar_hasta = time.monotonic() + self.apagado_de(self.cfg["modo"])["dura"] + 1.0

    @property
    def probando(self):
        return time.monotonic() < self._probar_hasta

    @property
    def por_bloqueo(self):
        return self.bloqueado and self.cfg["al_bloquear"]

    @property
    def en_apagado(self):
        """Está apagándose, apagado o volviendo por un motivo que no es la falta de uso."""
        return self.probando or self.por_bloqueo or self._avance > 0 or self._vuelta < 1

    def mirar_sesion(self):
        """Se entera de si Windows se bloqueó. Al taparse y al destaparse el escritorio da por sueltas todas las teclas."""
        bloqueado, tapado = self.sesion.estado()
        if tapado != self._tapado:
            self._tapado = tapado
            self.pulsaciones.olvidar()
            self.eventos.extend((n, False) for n in self._bajas)
        if bloqueado != self.bloqueado:
            self.bloqueado, self._ultimo_toque = bloqueado, time.monotonic()  # al volver, la espera empieza de cero
            rutas.anotar("Windows bloqueado" if bloqueado else "Windows desbloqueado")

    def con_descanso(self, colores, modo, dt):
        """Apaga el teclado con el efecto elegido si nadie lo toca o si se bloquea Windows, y después vuelve."""
        a, f, ahora = self.apagado_de(modo), self.ficha(modo), time.monotonic()
        if f and f.usa_teclas:
            quieto = 0 if getattr(self._instancia, "apretadas", None) else ahora - self._ultimo_toque
        else:
            quieto = min(self.actividad.segundos(), ahora - self._ultimo_toque)
        if self.grupo_de(modo) == MUSICA:
            quieto = min(quieto, self.captura.silencio)  # con música nunca se apaga
        probando, por_bloqueo = self.probando, self.por_bloqueo
        if probando or por_bloqueo or a["activo"] and quieto >= a["espera"]:
            if self._avance == 0:
                self._azar = [random.random() for _ in self.teclas]
                self._oscuro = sum(max(c) for c in colores) < 0.15 * len(colores)
            antes, self._avance = self._avance, min(1.0, self._avance + dt / max(0.1, a["dura"]))
            if self._avance == 1 and antes < 1 and not (probando or por_bloqueo) and hasattr(self._instancia, "al_apagarse"):
                self._instancia.al_apagarse()
            if probando and self._oscuro:  # para que se aprecie aunque el modo esté a oscuras
                colores = [hsv_to_rgb(k.x * 0.8, 1.0, 0.8) for k in self.teclas]
            if self._avance == 1:
                self._visto = [(0.0, 0.0, 0.0)] * len(colores)
            else:
                self._visto = [tuple(min(1.0, max(0.0, x)) for x in c) for c in EFECTOS[a["efecto"]](self._avance, self.teclas, colores, self._azar, self._origen)]
            return self._visto
        if self._avance:
            self._avance, self._vuelta = 0.0, 0.0
        if self._vuelta < 1:  # vuelve rápido desde lo que se estaba viendo
            self._vuelta = min(1.0, self._vuelta + dt / 0.18)
            return [tuple(x + (y - x) * self._vuelta for x, y in zip(v, c)) for v, c in zip(self._visto, colores)]
        return colores

    def con_calma(self, colores, dt):
        """Qué muestran los modos de música cuando no suena nada, según lo elegido en "En silencio"."""
        meta, demora = (0.0, 0.15) if self.captura.sonando else (1.0, 0.7)
        self._calma += (meta - self._calma) * min(1.0, dt / demora)
        if self._calma < 0.01:
            return colores
        que = self.cfg["en_silencio"]
        prendida = que != NADA
        self._luz += (prendida - self._luz) * min(1.0, dt / (0.12 if prendida else 0.8))
        self._t_calma += dt
        t, nivel, resto = self._t_calma, self.cfg["fondo"] / 255 * self._calma * self._luz, 1 - self._calma * (1 - self._luz)
        sal = []
        for k, c in zip(self.teclas, colores):
            if que == ONDA:
                ola = 0.5 + 0.5 * math.sin(k.x * 5 - t * 0.9 + math.sin(k.y * 2 + t * 0.4))
                luz = hsv_to_rgb((0.58 + t / 110 + k.x * 0.12) % 1, 1.0, min(1.0, nivel * 1.7) * (0.25 + 0.75 * ola))
            else:
                luz = tuple(x * nivel for x in self.audio.fondo)
            sal.append(tuple(max(a * resto, b) for a, b in zip(c, luz)))
        return sal

    def cuadro_eq(self, fondo):
        c = self.cfg
        n, p = [_b(v) for v in self.audio.bandas], [_b(v) for v in self.audio.picos]
        sal = []
        for k in self.teclas:
            h, s, v = eq_tecla(n, p, k.b0, k.b1, k.fila, c["estilo"], c["tono"], c["saturacion"], c["picos"], fondo)
            sal.append(hsv_to_rgb(h / 255, s / 255, v / 255))
        return sal

    def cuadro_modo(self, ficha, dt):
        if ficha is not self._activa:
            self._activa, self._instancia, self._t_modo = ficha, None, 0.0
            self._bajas.clear()
            self._ultimo_toque = time.monotonic()
            self.eventos.clear()
        negro = [(0.0, 0.0, 0.0)] * len(self.teclas)
        if ficha.error:
            self.error_modo = ficha.error
            return negro
        if ficha.es_juego and not self.con_foco:
            self.eventos.clear()
            return [tuple(x * 0.25 for x in c) for c in self._ultimo] if self._instancia else negro
        try:
            if self._instancia is None:
                self._instancia = ficha.clase() if ficha.clase else ficha.modulo
            if ficha.usa_texto:
                ficha.modulo.TEXTO = self.cfg["texto"]
            if ficha.usa_teclas:
                self._instancia.ajustes = self.cfg
            self._t_modo += dt * (self.cfg["tacto_velocidad"] if ficha.grupo == TACTO else 1)
            while self.eventos:
                evento = self.eventos.popleft()
                if ficha.es_juego or ficha.usa_teclas:
                    self._ultimo_toque = time.monotonic()
                    self._origen = self._lugares.get(evento[0], self._origen)
                    (self._bajas.add if evento[1] else self._bajas.discard)(evento[0])
                    self._instancia.tecla(*evento)
            crudo = self._instancia.cuadro(self._t_modo, self.teclas, self.audio)
            sal = [tuple(min(1.0, max(0.0, float(x))) for x in c) for c in crudo]
            if len(sal) != len(self.teclas) or any(len(c) != 3 for c in sal):
                raise ValueError(f"cuadro() tiene que devolver {len(self.teclas)} colores (r, g, b)")
            if ficha.es_juego:
                self._anotar_record(ficha, self._instancia)
            self.error_modo, self._ultimo = None, sal
            return sal
        except Exception as e:
            self.error_modo = f"{ficha.nombre}: {type(e).__name__}: {e}"
            return negro

    def _bucle(self):
        while not self._parar.is_set():
            try:
                self._luces()
            except Exception as e:  # queda siempre abierto: ante cualquier falla se anota y se sigue
                rutas.anotar(f"falla en las luces, reinicio: {type(e).__name__}: {e}")
                self._activa = None
                self._parar.wait(1)

    def _luces(self):
        previo = proximo = desde = time.monotonic()
        revisar = conectar = completo = mirar = 0.0
        estilo_enviado, mandando, cuenta, enviados = None, False, 0, []
        contadas = self.captura.total
        while not self._parar.is_set():
            ahora = time.monotonic()
            dt, previo = min(0.1, max(1e-3, ahora - previo)), ahora
            if ahora > revisar:
                revisar = ahora + 1
                self.buscar_modos()
                self.fps, cuenta, desde = cuenta / max(1e-3, ahora - desde), 0, ahora
            if ahora > mirar:
                mirar = ahora + 0.2
                self.mirar_sesion()
            if not self.teclado.conectado and ahora > conectar:
                conectar = ahora + 3
                if self.teclado.conectar():
                    estilo_enviado, enviados = None, []
                    rutas.anotar("teclado conectado")
            if self.audio.sr != self.captura.sr:
                self.audio.configurar(self.captura.sr)
            self.audio.sensibilidad = self.cfg["sensibilidad"]
            total, muestras = self.captura.total, self.captura.ultimas()
            self.audio.procesar(None if muestras is None else muestras.mean(axis=1), dt, muestras, total - contadas)
            contadas = total

            modo = self.cfg["modo"]
            ficha = self.ficha(modo)
            self.pulsaciones.activar(bool(ficha) and ficha.usa_teclas and not self.pausado)
            hay_musica = self.captura.sonando or self.audio.picos.max() > 0
            eq_con_fondo = modo != PINTADO and not ficha and (self.cfg["fondo_tema"] or not hay_musica or self.en_apagado)
            if modo == PINTADO or ficha or eq_con_fondo:
                fps = FPS_PIXELES
                if eq_con_fondo:  # el firmware no sabe pintar un fondo de otro color: el cuadro se arma acá
                    self._activa, self.error_modo, estilo_enviado = None, None, None
                    self.colores = self.cuadro_eq(self.cfg["fondo"] if hay_musica and not self.cfg["fondo_tema"] else 0)
                    if self.cfg["fondo_tema"]:
                        self.colores = self.con_fondo(self.colores, dt)
                    self.colores = self.con_calma(self.colores, dt)
                elif ficha:
                    self.colores = self.cuadro_modo(ficha, dt)
                    if ficha.grupo == MUSICA and self.cfg["fondo_tema"] and getattr(ficha.modulo, "FONDO", True):
                        self.colores = self.con_fondo(self.colores, dt)
                    if ficha.grupo == TACTO and self.cfg["tacto_fondo"] and getattr(ficha.modulo, "FONDO", True):
                        piso = hsv_to_rgb(self.cfg["tacto_tono"] / 255, 1.0, self.cfg["tacto_fondo"] / 255)
                        self.colores = [tuple(map(max, c, piso)) for c in self.colores]
                    if ficha.grupo == MUSICA and not ficha.error:
                        self.colores = self.con_calma(self.colores, dt)
                else:
                    self._activa, self.error_modo = None, None
                    pintado = self.cfg["pintado"]
                    self.colores = [tuple(pintado.get(str(k.led), (0, 0, 0))) for k in self.teclas]
                if modo != self._modo_previo:
                    self._modo_previo, self._avance, self._vuelta, self._probar_hasta, self._ultimo_toque = modo, 0.0, 1.0, 0.0, time.monotonic()
                self.colores = self.con_descanso(self.colores, modo, dt)
                if not self.captura.sonando and self.grupo_de(modo) == MUSICA and not (self.probando or self.por_bloqueo):
                    fps = FPS_CALMA
                cuadro = [(0, 0, 0)] * LEDS
                for k, c in zip(self.teclas, self.colores):
                    cuadro[k.led] = tuple(_b(x) for x in c)
                todos = paquetes_pixeles(cuadro)
                # Solo viajan los trozos que cambiaron, y una vez por segundo el cuadro entero.
                if ahora > completo or len(enviados) != len(todos):
                    completo, paquetes = ahora + 1, todos
                else:
                    paquetes = [p for p, antes in zip(todos[:-1], enviados) if p != antes] + todos[-1:]
                enviados = todos
            else:
                fps, self._activa, self.error_modo, enviados = FPS_EQ, None, None, []
                self.colores, c, paquetes, self._calma = self.cuadro_eq(self.cfg["fondo"]), self.cfg, [], 0.0
                estilo = paquete_estilo(c["estilo"], c["tono"], c["saturacion"], c["picos"], c["fondo"])
                if estilo != estilo_enviado:
                    paquetes.append(estilo)
                    estilo_enviado = estilo
                paquetes.append(paquete_eq(self.audio.bandas, self.audio.picos))
            if self.pausado:
                fps, enviados, estilo_enviado, paquetes = FPS_PAUSA, [], None, []
                self.colores = [(0.0, 0.0, 0.0)] * len(self.teclas)
            if self.teclado.conectado:
                if paquetes:
                    mandando = all(self.teclado.enviar(p) for p in paquetes)
                    if not mandando:
                        rutas.anotar(f"se cortó el teclado: {self.teclado.error}")
                elif mandando:
                    self.teclado.enviar(bytes([CMD_SOLTAR]))
                    mandando = False
            cuenta += 1
            proximo = max(proximo + 1 / fps, time.monotonic())
            self._parar.wait(max(0.0, proximo - time.monotonic()))

    def arrancar(self):
        rutas.anotar(f"arranca la versión {rutas.VERSION}, modo {self.cfg['modo']}")
        self._hilo.start()

    def guardar_si_cambio(self):
        """Al apagar Windows el programa no llega a despedirse: por eso se guarda solo cada tanto."""
        if json.dumps(self.cfg, sort_keys=True) != self._guardado:
            self.guardar()

    def guardar(self):
        self._guardado = json.dumps(self.cfg, sort_keys=True)
        temporal = rutas.CONFIG + ".tmp"
        with open(temporal, "w", encoding="utf8") as f:
            json.dump(self.cfg, f, ensure_ascii=False, indent=1)
        os.replace(temporal, rutas.CONFIG)

    def cerrar(self):
        self._parar.set()
        self._hilo.join(2)
        self.pulsaciones.activar(False)
        if self.teclado.conectado:
            self.teclado.enviar(bytes([CMD_SOLTAR]))
            self.teclado.cerrar()
        self.captura.cerrar()
        self.guardar()
