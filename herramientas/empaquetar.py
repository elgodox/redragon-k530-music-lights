"""Arma lo que se publica: el instalador (programa con PyInstaller -> zip -> un solo archivo) y el zip con el firmware.

Uso: empaquetar.py [código] [carpeta de salida]
"""
import os, shutil, subprocess, sys, tempfile, time, zipfile
raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); pedido = sys.argv[1:3]
codigo, salida = map(os.path.abspath, pedido + [os.path.join(raiz, "luces"), os.path.join(raiz, "instalador")][len(pedido):]); sys.path.insert(0, codigo)
from rutas import VERSION
t = tempfile.mkdtemp(prefix="k530_"); f = os.path.join(t, "fuente"); shutil.copytree(codigo, f, ignore=shutil.ignore_patterns("__pycache__", "config.json*"))
n = [int(x) for x in (VERSION + ".0.0").split(".")[:4]] + [0]; n = tuple(n[:4])
def version(nombre):
    p = os.path.join(t, nombre + ".txt")
    datos = "".join(f"StringStruct({k!r},{v!r})," for k, v in (("CompanyName", "Luces K530"), ("FileDescription", nombre), ("FileVersion", VERSION), ("ProductName", "Luces K530"), ("ProductVersion", VERSION)))
    open(p, "w", encoding="utf8").write(f"VSVersionInfo(ffi=FixedFileInfo(filevers={n},prodvers={n},mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=[StringFileInfo([StringTable('040a04b0',[{datos}])]),VarFileInfo([VarStruct('Translation',[1034,1200])])])")
    return p
def armar(guion, nombre, *extra):
    r = subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--windowed", "--log-level", "WARN", "--name", nombre, "--icon", os.path.join(f, "icono.ico"), "--version-file", version(nombre),
                        "--distpath", os.path.join(t, "dist"), "--workpath", os.path.join(t, "work"), "--specpath", t, "--add-data", os.path.join(f, "icono.ico") + ";.", "--exclude-module", "PIL", *extra, os.path.join(f, guion)], cwd=f)
    if r.returncode: sys.exit(f"PyInstaller falló con {guion}")
t0 = time.time()
import importlib.metadata as md  # las licencias de lo que va adentro
lic = os.path.join(f, "licencias"); os.makedirs(lic); shutil.copy2(os.path.join(raiz, "LICENSE"), os.path.join(lic, "Luces K530.txt")); shutil.copy2(os.path.join(sys.base_prefix, "LICENSE.txt"), os.path.join(lic, "Python.txt"))
for b in ("numpy", "hidapi", "PyAudioWPatch", "pyinstaller"):
    propias = [a for a in md.files(b) if ".dist-info" in str(a) and any(x in a.name.upper() for x in ("LICENSE", "COPYING", "NOTICE"))]; assert propias, "sin licencia: " + b
    for i, a in enumerate(propias): shutil.copy2(a.locate(), os.path.join(lic, f"{b}{'-' + str(i + 1) if i else ''}.txt"))
usables = "utiles random math time colorsys datetime itertools collections functools json statistics numpy ctypes.wintypes shutil threading".split()  # lo que puede importar un modo
armar("app.py", "Luces K530", *sum((["--add-data", os.path.join(f, d) + ";" + e] for d, e in (("teclas.json", "."), ("licencias", "licencias"), ("modos", "modos"), ("juegos", "juegos"), ("tacto", "tacto"))), []), *sum((["--hidden-import", h] for h in usables), []))
carpeta = os.path.join(t, "dist", "Luces K530"); paquete = os.path.join(f, "programa.zip")
with zipfile.ZipFile(paquete, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for d, _, aa in os.walk(carpeta):
        for a in aa: p = os.path.join(d, a); z.write(p, os.path.relpath(p, carpeta))
print("programa: %.0f MB, zip %.0f MB, %.0f s" % (sum(os.path.getsize(os.path.join(d, a)) for d, _, aa in os.walk(carpeta) for a in aa) / 1e6, os.path.getsize(paquete) / 1e6, time.time() - t0))
armar("instalador.py", "Instalar Luces K530", "--onefile", "--add-data", paquete + ";.", "--exclude-module", "numpy")
os.makedirs(salida, exist_ok=True); fin = shutil.copy2(os.path.join(t, "dist", "Instalar Luces K530.exe"), os.path.join(salida, "Instalar-Luces-K530.exe")); shutil.rmtree(t, ignore_errors=True)
print("instalador: %s, %.0f MB, %.0f s" % (fin, os.path.getsize(fin) / 1e6, time.time() - t0))
with zipfile.ZipFile(os.path.join(salida, "Firmware-K530.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for a in ("Grabar firmware.cmd", "Volver al firmware de fabrica.cmd", "herramientas/flashear.ps1", "firmware/k530_luces.bin", "docs/FIRMWARE.md", "LICENSE"):
        z.write(os.path.join(raiz, a), "Firmware-K530/" + a)
