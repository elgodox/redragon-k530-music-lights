"""Instalar y desinstalar para el usuario actual, sin permisos de administrador."""
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import winreg
import zipfile

import bandeja

NOMBRE = "Luces K530"
MARCA = "luces_k530.instalado"  # solo se borra o reemplaza una carpeta que tenga este archivo
CLAVE = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\LucesK530"
ESCRITORIO, MENU, INICIO = 0x10, 0x02, 0x07
CARPETA = os.path.join(os.environ["LOCALAPPDATA"], "Programs", NOMBRE)


def carpeta_windows(cual):
    b = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, cual, None, 0, b)
    return b.value


def acceso(cual):
    return os.path.join(carpeta_windows(cual), NOMBRE + ".lnk")


def _comando():
    if getattr(sys, "frozen", False):
        return sys.executable, "--minimizado"
    aqui = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(sys.executable), "pythonw.exe"), f'"{os.path.join(aqui, "app.py")}" --minimizado'


def inicia_con_windows():
    return os.path.exists(acceso(INICIO))


def poner_inicio(activo):
    if activo:
        crear_acceso(acceso(INICIO), *_comando(), icono=os.path.join(os.path.dirname(os.path.abspath(__file__)), "icono.ico"))
    elif inicia_con_windows():
        os.remove(acceso(INICIO))


def crear_acceso(archivo, programa, argumentos="", icono=None):
    """Crea un acceso directo con la interfaz IShellLink de Windows."""
    ole = ctypes.OleDLL("ole32")
    ole.CoInitialize(None)

    def guid(texto):
        return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(texto).bytes_le)

    def llamar(objeto, indice, *args, resultado=ctypes.HRESULT):
        tabla = ctypes.cast(ctypes.cast(objeto, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        tipos = [ctypes.c_wchar_p if isinstance(a, str) else ctypes.c_int if isinstance(a, int) else ctypes.c_void_p for a in args]
        return ctypes.WINFUNCTYPE(resultado, ctypes.c_void_p, *tipos)(tabla[indice])(objeto, *args)

    enlace, fichero = ctypes.c_void_p(), ctypes.c_void_p()
    ole.CoCreateInstance(guid("00021401-0000-0000-C000-000000000046"), None, 1, guid("000214F9-0000-0000-C000-000000000046"), ctypes.byref(enlace))
    try:
        llamar(enlace, 20, programa)
        llamar(enlace, 9, os.path.dirname(programa))
        llamar(enlace, 11, argumentos)
        if icono:
            llamar(enlace, 17, icono, 0)
        llamar(enlace, 0, ctypes.cast(guid("0000010B-0000-0000-C000-000000000046"), ctypes.c_void_p), ctypes.cast(ctypes.byref(fichero), ctypes.c_void_p))
        llamar(fichero, 6, archivo, 1)
    finally:
        for objeto in (fichero, enlace):
            if objeto:
                llamar(objeto, 2, resultado=ctypes.c_ulong)  # Release


def cerrar_programa(espera=8):
    """Le pide al programa que está corriendo que salga y espera a que termine."""
    u = ctypes.windll.user32
    fin = time.monotonic() + espera
    while (ventana := u.FindWindowW("TkTopLevel", NOMBRE)) or u.FindWindowW(bandeja.CLASE, None):
        if not bandeja.avisar_a_la_abierta("salir") and ventana:
            u.PostMessageW(ventana, 0x0010, 0, 0)  # la versión 2.0 no tenía ícono: se cierra con la X
        if time.monotonic() > fin:
            return False
        time.sleep(0.4)
    time.sleep(0.6)
    return True


def abrir(programa, *argumentos):
    """Abre otro programa sin que herede nada de este: si no, dejaría trabada la carpeta que hay que reemplazar."""
    limpio = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "TCL_", "TK_"))}
    propias = getattr(sys, "_MEIPASS", None)
    if propias:
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    try:
        subprocess.Popen([programa, *argumentos], cwd=os.path.dirname(programa), env=limpio)
    finally:
        if propias:
            ctypes.windll.kernel32.SetDllDirectoryW(propias)


def _borrar_propia(carpeta):
    if os.path.isdir(carpeta):
        marca = os.path.join(carpeta, MARCA)
        if not os.path.exists(marca):
            raise RuntimeError(f"La carpeta {carpeta} no es de este programa, no la toco")
        for a in os.scandir(carpeta):  # la marca va última: si algo falla a mitad, la carpeta se sigue reconociendo
            if a.is_dir(follow_symlinks=False):
                shutil.rmtree(a.path)
            elif a.name != MARCA:
                os.remove(a.path)
        os.remove(marca)
        os.rmdir(carpeta)


def _renombrar(de, a, espera=12):
    """Al cerrarse, un programa puede tardar un poco en soltar sus archivos (o los está mirando el antivirus)."""
    fin = time.monotonic() + espera
    while True:
        try:
            os.rename(de, a)
            return
        except PermissionError:
            if time.monotonic() > fin:
                raise
            time.sleep(0.4)


def instalar(paquete, version, carpeta=CARPETA, escritorio=True, inicio=False, registrar=True):
    nueva, vieja = carpeta + ".nueva", carpeta + ".vieja"
    _borrar_propia(nueva)
    _borrar_propia(vieja)
    os.makedirs(nueva)
    open(os.path.join(nueva, MARCA), "w").close()
    with zipfile.ZipFile(paquete) as z:
        z.extractall(nueva)
    if os.path.isdir(carpeta):
        if not os.path.exists(os.path.join(carpeta, MARCA)):
            raise RuntimeError(f"Ya existe {carpeta} y no es de este programa")
        _renombrar(carpeta, vieja)
    try:
        _renombrar(nueva, carpeta)
    except OSError:
        if os.path.isdir(vieja):  # vuelve la que estaba
            _renombrar(vieja, carpeta)
        raise
    try:
        _borrar_propia(vieja)
    except OSError:
        pass  # algún archivo sigue en uso: se borra en la próxima instalación
    programa = os.path.join(carpeta, NOMBRE + ".exe")
    if registrar:
        crear_acceso(acceso(MENU), programa)
        if escritorio:
            crear_acceso(acceso(ESCRITORIO), programa)
        if inicio:
            crear_acceso(acceso(INICIO), programa, "--minimizado")
        peso = sum(os.path.getsize(os.path.join(d, a)) for d, _, aa in os.walk(carpeta) for a in aa) // 1024
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CLAVE) as k:
            for n, v in (("DisplayName", NOMBRE), ("DisplayVersion", version), ("Publisher", "Luces K530"), ("DisplayIcon", programa),
                         ("InstallLocation", carpeta), ("UninstallString", f'"{programa}" --desinstalar')):
                winreg.SetValueEx(k, n, 0, winreg.REG_SZ, v)
            for n, v in (("EstimatedSize", peso), ("NoModify", 1), ("NoRepair", 1)):
                winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, v)
    return programa


def desinstalar(silencioso=False):
    def cartel(texto, tipo):
        return 6 if silencioso else ctypes.windll.user32.MessageBoxW(None, texto, "Desinstalar " + NOMBRE, tipo)

    carpeta = os.path.dirname(os.path.abspath(sys.executable))
    if not getattr(sys, "frozen", False) or os.path.basename(carpeta) != NOMBRE or not os.path.exists(os.path.join(carpeta, MARCA)):
        cartel("Esta copia no está instalada: alcanza con borrar su carpeta.", 0x40)
        return
    if cartel("¿Desinstalar Luces K530?\n\nTus modos y ajustes se conservan en %APPDATA%\\Luces K530.", 0x24) != 6:
        return
    if not cerrar_programa():
        cartel("Cerrá la ventana de Luces K530 y volvé a intentar.", 0x30)
        return
    if os.path.normcase(carpeta) == os.path.normcase(CARPETA):
        for cual in (ESCRITORIO, MENU, INICIO):
            if os.path.exists(acceso(cual)):
                os.remove(acceso(cual))
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CLAVE)
        except FileNotFoundError:
            pass
    # Un programa no puede borrarse a sí mismo mientras corre: lo termina la consola unos segundos después.
    subprocess.Popen(f'cmd /c ping -n 4 127.0.0.1 >nul & rmdir /s /q "{carpeta}"', cwd=tempfile.gettempdir(), creationflags=0x08000000)
    cartel("Listo, se desinstaló Luces K530.", 0x40)
