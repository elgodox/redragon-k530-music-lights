"""Dónde vive cada cosa: el programa puede estar instalado o correr desde el código."""
import os
import shutil
import sys
import time

VERSION = "2.8.1"
REPO = "elgodox/redragon-k530-music-lights"  # de acá salen las actualizaciones
AQUI = os.path.dirname(os.path.abspath(__file__))
INSTALADO = bool(getattr(sys, "frozen", False))
DATOS = os.environ.get("K530_DATOS") or os.path.join(os.environ["APPDATA"], "Luces K530")
CONFIG = os.path.join(DATOS, "config.json")
MODOS_PROPIOS = os.path.join(DATOS, "modos")
MODOS, TACTO, JUEGOS = (os.path.join(AQUI, d) for d in ("modos", "tacto", "juegos"))


def anotar(texto):
    """Registro corto de lo que va pasando, para entender un problema después."""
    archivo = os.path.join(DATOS, "registro.txt")
    try:
        if os.path.exists(archivo) and os.path.getsize(archivo) > 100_000:
            os.replace(archivo, archivo + ".anterior")
        with open(archivo, "a", encoding="utf8") as f:
            f.write(time.strftime("%d/%m/%Y %H:%M:%S  ") + texto + "\n")
    except OSError:
        pass  # el registro nunca tiene que frenar las luces


def preparar():
    os.makedirs(MODOS_PROPIOS, exist_ok=True)
    vieja = os.path.join(AQUI, "config.json")  # la primera versión guardaba al lado del código
    if not INSTALADO and not os.path.exists(CONFIG) and os.path.exists(vieja):
        shutil.copyfile(vieja, CONFIG)
