"""Instalador de Luces K530: un solo archivo con el programa adentro."""
import ctypes
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk

import instalacion
from rutas import VERSION, anotar

PAQUETE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "programa.zip")
FONDO, PANEL, TEXTO, SUAVE, ACENTO = "#13151a", "#1f232c", "#eceef4", "#99a2b3", "#ff3b4e"


class Ventana:
    def __init__(self, raiz):
        self.raiz, self.programa = raiz, None
        e = max(1.0, raiz.winfo_fpixels("1i") / 96)
        self.px = lambda n: int(n * e)
        raiz.title("Instalar Luces K530")
        raiz.configure(bg=FONDO)
        raiz.resizable(False, False)
        raiz.iconbitmap(os.path.join(os.path.dirname(PAQUETE), "icono.ico"))
        st = ttk.Style(raiz)
        st.theme_use("clam")
        st.configure("TCheckbutton", background=FONDO, foreground=TEXTO, font=("Segoe UI", 10), indicatorbackground=PANEL, indicatorforeground="white")
        st.map("TCheckbutton", background=[("active", FONDO)], indicatorbackground=[("selected", ACENTO)])
        st.configure("TProgressbar", background=ACENTO, troughcolor=PANEL, bordercolor=PANEL)
        m = self.px(26)
        tk.Label(raiz, text="Luces K530", bg=FONDO, fg=TEXTO, font=("Segoe UI Semibold", 20)).pack(anchor="w", padx=m, pady=(m, 0))
        tk.Label(raiz, text="Ecualizador, modos de luces y minijuegos para el Redragon K530.", bg=FONDO, fg=SUAVE, font=("Segoe UI", 10)).pack(anchor="w", padx=m)
        tk.Label(raiz, justify="left", wraplength=self.px(430), bg=PANEL, fg=TEXTO, font=("Segoe UI", 9), padx=self.px(12), pady=self.px(10),
                 text="El teclado tiene que tener grabado el firmware de luces y estar conectado por cable USB. Sin eso, el programa abre igual pero solo muestra la vista previa.").pack(padx=m, pady=self.px(16), fill="x")
        self.escritorio, self.inicio = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        self.casillas = [ttk.Checkbutton(raiz, text=t, variable=v) for t, v in (("Crear un acceso directo en el escritorio", self.escritorio), ("Iniciar con Windows, como ícono junto al reloj", self.inicio))]
        for c in self.casillas:
            c.pack(anchor="w", padx=m, pady=self.px(2))
        self.mensaje = tk.Label(raiz, text="Se instala solo para tu usuario, sin permisos de administrador.", bg=FONDO, fg=SUAVE, font=("Segoe UI", 9), justify="left", wraplength=self.px(430))
        self.mensaje.pack(anchor="w", padx=m, pady=(self.px(14), self.px(6)))
        self.barra = ttk.Progressbar(raiz, mode="indeterminate", length=self.px(430))
        self.boton = tk.Label(raiz, text="Instalar", bg=ACENTO, fg="white", font=("Segoe UI Semibold", 11), padx=self.px(26), pady=self.px(9), cursor="hand2")
        self.boton.bind("<Button-1>", lambda ev: self.accion())
        self.boton.pack(anchor="e", padx=m, pady=(self.px(6), m))
        self.accion = self.instalar

    def instalar(self):
        self.accion = lambda: None
        self.boton["text"] = "Instalando…"
        self.barra.pack(padx=self.px(26), pady=self.px(4), before=self.boton)
        self.barra.start(12)
        opciones, self.error = (self.escritorio.get(), self.inicio.get()), None
        self.hilo = threading.Thread(target=self.trabajar, args=opciones, daemon=True)
        self.hilo.start()
        self.esperar()

    def trabajar(self, escritorio, inicio):
        try:
            if not instalacion.cerrar_programa():
                raise RuntimeError("Luces K530 está abierto. Cerralo y volvé a intentar.")
            self.programa = instalacion.instalar(PAQUETE, VERSION, escritorio=escritorio, inicio=inicio)
        except Exception as e:  # se muestra en la ventana
            self.error = str(e)

    def esperar(self):
        if self.hilo.is_alive():
            self.raiz.after(100, self.esperar)
            return
        self.barra.stop()
        self.barra.pack_forget()
        if self.error:
            self.mensaje.configure(text="No se pudo instalar: " + self.error, fg=ACENTO)
            self.boton["text"], self.accion = "Reintentar", self.instalar
            return
        for c in self.casillas:
            c.pack_forget()
        self.mensaje.configure(text="¡Listo! Ya está instalado. Lo encontrás en el menú Inicio como Luces K530.", fg=TEXTO)
        self.boton["text"], self.accion = "Abrir", self.abrir

    def abrir(self):
        instalacion.abrir(self.programa)
        self.raiz.destroy()


def actualizar(visible):
    """Lo pide el programa ya instalado. Respeta los accesos directos que haya, y si algo falla vuelve a abrir el que estaba."""
    programa, argumentos = os.path.join(instalacion.CARPETA, instalacion.NOMBRE + ".exe"), [] if visible else ["--minimizado"]
    try:
        if not instalacion.cerrar_programa(20):
            raise RuntimeError("el programa no se cerró")
        instalacion.instalar(PAQUETE, VERSION, escritorio=os.path.exists(instalacion.acceso(instalacion.ESCRITORIO)), inicio=instalacion.inicia_con_windows())
        argumentos.append("--actualizado")
    except Exception as e:  # pase lo que pase, las luces tienen que volver
        anotar(f"no se pudo actualizar a la {VERSION}: {type(e).__name__}: {e}")
    instalacion.abrir(programa, *argumentos)


def principal():
    if "--silencioso" in sys.argv:  # para pruebas: instala en otra carpeta sin accesos directos ni registro
        instalacion.instalar(PAQUETE, VERSION, carpeta=sys.argv[sys.argv.index("--carpeta") + 1], registrar=False)
        return
    if "--actualizar" in sys.argv:
        actualizar("--visible" in sys.argv)
        return
    if "--automatico" in sys.argv:  # instala con las opciones de siempre, sin preguntar, y lo deja andando
        if not instalacion.cerrar_programa():
            sys.exit("Luces K530 está abierto y no se cerró")
        instalacion.abrir(instalacion.instalar(PAQUETE, VERSION, inicio=True), "--minimizado")
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    raiz = tk.Tk()
    Ventana(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    principal()
