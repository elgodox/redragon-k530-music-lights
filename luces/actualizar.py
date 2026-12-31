"""Mantiene el programa al día con lo que se publica en GitHub.

Le pregunta a GitHub cuál es la última versión y, si es más nueva, baja su instalador. No manda ningún dato del
usuario. El archivo solo se usa si viene de las publicaciones de este proyecto y su huella SHA-256 coincide con la
que informa GitHub.
"""
import hashlib
import http.client
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.request

import instalacion
import rutas

API = f"https://api.github.com/repos/{rutas.REPO}/releases/latest"
# Si el repositorio cambia de nombre, GitHub redirige la consulta y contesta con el nombre nuevo: se exige el dueño, no el nombre.
BAJADAS = re.compile(rf"https://github\.com/{re.escape(rutas.REPO.split('/')[0])}/[\w.-]+/releases/download/[\w./-]+")
ARCHIVO = "Instalar-Luces-K530.exe"
CARPETA = os.path.join(rutas.DATOS, "actualizacion")
PRIMERA, CADA, REINTENTO = 40, 12 * 3600, 1800  # segundos
MAXIMO = 200_000_000
INTENTOS = 2  # si una versión no se deja instalar, no insiste para siempre


def numeros(version):
    """"v2.10" -> (2, 10, 0, 0), para comparar. None si no es una versión."""
    m = re.fullmatch(r"v?(\d+(?:\.\d+){0,3})", str(version).strip())
    return tuple(([int(x) for x in m[1].split(".")] + [0] * 3)[:4]) if m else None


def _pedir(url, tipo):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Luces-K530", "Accept": tipo}), timeout=20)


def _huella(archivo):
    with open(archivo, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def buscar():
    """La publicación más nueva que esta versión, o None si ya está al día."""
    with _pedir(API, "application/vnd.github+json") as r:
        datos = json.loads(r.read(2_000_000))
    nueva = numeros(datos.get("tag_name"))
    if not nueva or nueva <= numeros(rutas.VERSION) or datos.get("draft") or datos.get("prerelease"):
        return None
    a = next((a for a in datos.get("assets", []) if a.get("name") == ARCHIVO), None)
    if not a:
        raise ValueError("la publicación no tiene instalador")
    huella = re.fullmatch(r"sha256:([0-9a-f]{64})", a.get("digest") or "")
    if not huella or not BAJADAS.fullmatch(a["browser_download_url"]) or not 0 < a["size"] <= MAXIMO:
        raise ValueError("la publicación no tiene los datos para comprobarla")
    return {"version": datos["tag_name"].strip().lstrip("v"), "url": a["browser_download_url"], "huella": huella[1], "peso": a["size"]}


def bajar(info):
    """Baja el instalador y lo comprueba. Devuelve la ruta."""
    destino = os.path.join(CARPETA, f"Instalar-{info['version']}.exe")
    if os.path.exists(destino) and _huella(destino) == info["huella"]:
        return destino
    os.makedirs(CARPETA, exist_ok=True)
    parcial, bajado = destino + ".parcial", 0
    try:
        with _pedir(info["url"], "application/octet-stream") as r, open(parcial, "wb") as f:
            while trozo := r.read(1 << 16):
                bajado += len(trozo)
                if bajado > info["peso"]:
                    raise ValueError("el archivo es más grande que lo anunciado")
                f.write(trozo)
        if _huella(parcial) != info["huella"]:
            raise ValueError("el archivo bajado no coincide con el publicado")
        os.replace(parcial, destino)
    finally:
        if os.path.exists(parcial):
            os.remove(parcial)
    return destino


class Actualizador:
    """Busca en un hilo propio. .lista es la versión ya bajada y comprobada, o None.

    .avisos junta los resultados de las búsquedas pedidas a mano; los muestra la ventana.
    """

    def __init__(self, activado):
        self._activado = activado  # función: el usuario quiere que se actualice solo
        self.lista, self._info, self._archivo, self.instalando = None, None, None, False
        self.avisos, self._pedido, self._a_mano = [], threading.Event(), False
        self.a_pedido, self._intentos = False, 0  # a_pedido: la buscó el usuario, se instala sin esperar nada más
        propia = os.path.normcase(os.path.dirname(os.path.abspath(sys.executable))) == os.path.normcase(instalacion.CARPETA)
        self.posible = rutas.INSTALADO and propia  # desde el código o en una copia suelta no hay qué actualizar

    def arrancar(self):
        if self.posible:
            self._limpiar()
            threading.Thread(target=self._bucle, daemon=True).start()

    def pedir(self):
        """Buscar ahora, aunque la actualización automática esté sacada."""
        self._a_mano = True
        self._pedido.set()

    def _bucle(self):
        espera = PRIMERA
        while True:
            self._pedido.wait(espera)
            self._pedido.clear()
            espera = CADA if self.revisar() else REINTENTO

    def revisar(self):
        a_mano, self._a_mano = self._a_mano, False
        if not (a_mano or self._activado()):
            return True
        try:
            info = buscar()
            if info:
                self._archivo = bajar(info)
                if self.lista != info["version"]:
                    rutas.anotar(f"hay una versión nueva: {info['version']}")
                self._info, self._intentos = info, self._leer_intentos(info["version"])
                self.lista, self.a_pedido = info["version"], a_mano
            if a_mano:
                self.avisos.append(("Hay una versión nueva", f"Se instala la {info['version']}. Las luces vuelven en unos segundos.") if info
                                   else ("Ya tenés la última versión", f"Luces K530 {rutas.VERSION}"))
            return True
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError) as e:  # sin internet, GitHub caído o una respuesta rara: se prueba más tarde
            if a_mano:
                self.avisos.append(("No pude buscar actualizaciones", "Fijate si hay internet y probá de nuevo."))
                rutas.anotar(f"no pude buscar actualizaciones: {type(e).__name__}: {e}")
            return False

    # ----- instalar -----
    @staticmethod
    def _leer_intentos(version):
        try:
            with open(os.path.join(CARPETA, "intentos.json"), encoding="utf8") as f:
                return int(json.load(f).get(version, 0))
        except (OSError, ValueError, AttributeError, TypeError):
            return 0

    @property
    def puede_sola(self):
        return bool(self.lista) and not self.instalando and (self.a_pedido or self._activado() and self._intentos < INTENTOS)

    def instalar(self, visible):
        """Arranca el instalador, que cierra este programa, lo reemplaza y lo vuelve a abrir."""
        if not self.lista or self.instalando:
            return False
        self.a_pedido, self._intentos = False, self._intentos + 1
        try:
            with open(os.path.join(CARPETA, "intentos.json"), "w", encoding="utf8") as f:
                json.dump({self.lista: self._intentos}, f)
            if _huella(self._archivo) != self._info["huella"]:
                raise ValueError("el instalador cambió desde que se bajó")
            rutas.anotar(f"actualizo de la {rutas.VERSION} a la {self.lista}")
            instalacion.abrir(self._archivo, "--actualizar", *(["--visible"] if visible else []))
            self.instalando = True
        except (OSError, ValueError) as e:
            rutas.anotar(f"no pude actualizar: {type(e).__name__}: {e}")
            self.lista = None
        return self.instalando

    def _limpiar(self):
        """Borra los instaladores ya usados."""
        for a in os.listdir(CARPETA) if os.path.isdir(CARPETA) else ():
            m = re.fullmatch(r"Instalar-([\d.]+)\.exe(\.parcial)?", a)
            if m and (m[2] or (numeros(m[1]) or (0,)) <= numeros(rutas.VERSION)):
                try:
                    os.remove(os.path.join(CARPETA, a))
                except OSError:
                    pass  # todavía lo está usando el instalador: queda para la próxima
        if os.path.isdir(CARPETA) and not any(a.endswith(".exe") for a in os.listdir(CARPETA)):
            shutil.rmtree(CARPETA, ignore_errors=True)
