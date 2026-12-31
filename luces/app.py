"""Ventana de Luces K530."""
import ctypes
import json
import os
import re
import subprocess
import sys
import time
import tkinter as tk
from tkinter import colorchooser, messagebox, simpledialog, ttk

import instalacion
import rutas
from actualizar import Actualizador
from apagados import EFECTOS
from bandeja import Bandeja, avisar_a_la_abierta
from motor import ECUALIZADOR, JUEGOS, MUSICA, PINTADO, PROPIOS, SILENCIO, TACTO, UNICOS, Motor
from teclado import ESTILOS

TITULO = "Luces K530"
FONDO, PANEL, BORDE, TEXTO, SUAVE, ACENTO = "#13151a", "#1f232c", "#2f3542", "#eceef4", "#99a2b3", "#ff3b4e"
PREDETERMINADA = "Predeterminada de Windows"
GRUPOS = [(MUSICA, "Música"), (UNICOS, "Únicos"), (TACTO, "Al tocar"), (JUEGOS, "Juegos"), (PROPIOS, "Mis modos")]
FIJOS = {ECUALIZADOR: "Las 14 bandas del sonido en vivo, de los graves a la izquierda a los agudos a la derecha.",
         PINTADO: "Pintá cada tecla como quieras. Clic pinta y clic derecho borra."}
# Códigos físicos de cada tecla: así los juegos andan igual con cualquier idioma de teclado.
FISICAS = dict(zip([1, *range(2, 14), 14, 15, *range(16, 28), 43, 58, *range(30, 41), 28, 42, *range(44, 54), 54, 57],
                   "Esc 1 2 3 4 5 6 7 8 9 0 - = Borrar Tab Q W E R T Y U I O P [ ] \\ Mayús A S D F G H J K L ; ' Enter Shift Z X C V B N M , . / ShiftD Espacio".split()))
POR_VK = {0x25: "Izquierda", 0x26: "Arriba", 0x27: "Derecha", 0x28: "Abajo"}
PLANTILLA = '''"""Modo propio. Guardá el archivo y se actualiza solo en el programa."""
from math import sin

from utiles import *

NOMBRE = "{nombre}"
DESCRIPCION = "Mi modo."


def cuadro(t, teclas, audio):
    """Devuelve un color (rojo, verde, azul), de 0 a 1, por cada tecla.

    t       segundos desde que arrancó el modo
    teclas  cada una tiene .nombre ("A", "Enter"...), .x y .y (0 a 1) y .fila (0 a 4)
    audio   .bandas (14 valores de 0 a 1), .graves, .medios, .agudos, .energia, .izq, .der
            .golpe   salta a 1 con cada golpe de graves y se apaga solo
            .golpes  cuántos golpes hubo (compararlo con el anterior para detectar uno nuevo)
            .fondo   color del momento del tema; .momento.nombre es "tranquilo", "medio" o "intenso"
    """
    colores = []
    for k in teclas:
        brillo = 0.3 + 0.2 * sin(t * 2 + k.y * 6) + 0.5 * audio.golpe
        colores.append(hsv(k.x + t * 0.1, 1, brillo))
    return colores
'''


class App:
    def __init__(self, raiz, motor=None, oculta=False):
        self.raiz, self.motor = raiz, motor or Motor()
        self.oculta, self.vueltas = oculta, 0
        self.e = max(1.0, raiz.winfo_fpixels("1i") / 96)  # escala de la pantalla
        self.u, self.margen = self.px(50), self.px(12)
        self.apretadas = set()
        self.grupo = None
        self.actualizador = Actualizador(lambda: self.motor.cfg["actualizar"])
        raiz.title(TITULO)
        raiz.configure(bg=FONDO)
        raiz.resizable(False, False)
        icono = os.path.join(rutas.AQUI, "icono.ico")
        if os.path.exists(icono):
            raiz.iconbitmap(default=icono)  # también para las ventanas de ajustes
        self.estilos()
        self.armar()
        raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        raiz.bind("<FocusIn>", lambda ev: self.foco(True))
        raiz.bind("<FocusOut>", lambda ev: raiz.after(50, lambda: self.foco(raiz.focus_displayof() is not None)))
        modo = self.motor.cfg["modo"]
        if modo not in self.motor.nombres():
            modo = ECUALIZADOR
        if oculta and self.motor.grupo_de(modo) == JUEGOS:
            modo = self.ultimo_modo()
        self.ver_grupo(self.motor.grupo_de(modo))
        self.elegir(modo)
        self.bandeja = Bandeja(icono, TITULO, self.menu_bandeja)
        if oculta and self.bandeja.viva:
            self.motor.con_foco = False
        else:
            self.mostrar()
        self.motor.arrancar()
        self.actualizador.arrancar()
        if "--actualizado" in sys.argv:
            self.bandeja.aviso("Luces K530 se actualizó", f"Ahora tenés la versión {rutas.VERSION}.")
        self.refrescar()

    def px(self, n):
        return int(round(n * self.e))

    def estilos(self):
        st = ttk.Style(self.raiz)
        st.theme_use("clam")
        st.configure(".", background=FONDO, foreground=TEXTO, fieldbackground=PANEL, font=("Segoe UI", 10), bordercolor=BORDE,
                     lightcolor=PANEL, darkcolor=PANEL, troughcolor=PANEL, arrowcolor=TEXTO, insertcolor=TEXTO)
        st.configure("Suave.TLabel", foreground=SUAVE)
        st.configure("Titulo.TLabel", font=("Segoe UI Semibold", 13))
        st.configure("TCombobox", background=PANEL, selectbackground=PANEL, selectforeground=TEXTO)
        st.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", TEXTO)])
        st.map("TCheckbutton", background=[("active", FONDO)], indicatorbackground=[("selected", ACENTO)])
        st.configure("TCheckbutton", indicatorbackground=PANEL, indicatorforeground="white")
        st.configure("Horizontal.TScale", background=ACENTO)
        for op, v in (("background", PANEL), ("foreground", TEXTO), ("selectBackground", ACENTO), ("selectForeground", "white")):
            self.raiz.option_add(f"*TCombobox*Listbox.{op}", v)

    def boton(self, donde, texto, accion, **op):
        b = tk.Label(donde, text=texto, bg=PANEL, fg=TEXTO, font=("Segoe UI", 10), padx=self.px(12), pady=self.px(6), cursor="hand2", **op)
        b.bind("<Button-1>", lambda ev: accion())
        b.bind("<Enter>", lambda ev: b["bg"] == PANEL and b.configure(bg=BORDE))
        b.bind("<Leave>", lambda ev: b["bg"] == BORDE and b.configure(bg=PANEL))
        return b

    # ----- armado -----
    def armar(self):
        m, c, u = self.margen, self.motor.cfg, self.u
        ancho = 15 * u + 2 * m
        self.lienzo = tk.Canvas(self.raiz, width=ancho, height=5 * u + 2 * m, bg="#08090b", highlightthickness=0, takefocus=True)
        self.lienzo.pack(padx=self.px(16), pady=(self.px(16), self.px(8)))
        self.dibujos = []
        for k in self.motor.teclas:
            x, y, w = k.rect
            x0, y0 = m + x * u + 2, m + y * u + 2
            r = self.lienzo.create_rectangle(x0, y0, x0 + w * u - 4, y0 + u - 4, outline="#262a33", fill="#000")
            t = self.lienzo.create_text(x0 + (w * u - 4) / 2, y0 + (u - 4) / 2, text=k.nombre, font=("Segoe UI", 9))
            self.dibujos.append((r, t))
        self.pausa = self.lienzo.create_text(ancho / 2, 2.5 * u + m, text="", fill="white", font=("Segoe UI Semibold", 16))
        for sec, f in (("<Button-1>", self.clic), ("<B1-Motion>", self.arrastre), ("<ButtonRelease-1>", self.suelta),
                       ("<Button-3>", lambda ev: self.pintar(ev, None)), ("<B3-Motion>", lambda ev: self.pintar(ev, None)),
                       ("<KeyPress>", lambda ev: self.tecla(ev, True)), ("<KeyRelease>", lambda ev: self.tecla(ev, False))):
            self.lienzo.bind(sec, f)

        barra = ttk.Frame(self.raiz)
        barra.pack(fill="x", padx=self.px(16), pady=(self.px(4), 0))
        self.pestanas = {}
        for g, texto in GRUPOS:
            b = self.boton(barra, texto, lambda g=g: self.ver_grupo(g))
            b.pack(side="left", padx=(0, self.px(6)))
            self.pestanas[g] = b
        self.b_nueva = self.boton(barra, "", lambda: self.actualizador.instalar(visible=True))
        self.b_nueva.configure(bg=ACENTO)
        self.caja = ttk.Frame(self.raiz, height=self.px(3 * 38 + 4))
        self.caja.pack(fill="x", padx=self.px(16), pady=self.px(8))
        self.caja.pack_propagate(False)
        self.caja.grid_propagate(False)
        self.botones = {}

        info = ttk.Frame(self.raiz)
        info.pack(fill="x", padx=self.px(16))
        self.nombre = ttk.Label(info, style="Titulo.TLabel")
        self.nombre.pack(side="left")
        self.juego = ttk.Label(info, foreground=ACENTO, font=("Segoe UI Semibold", 11))
        self.juego.pack(side="left", padx=self.px(16))
        self.b_apagado = self.boton(info, "", self.ver_apagado)
        self.b_apagado.pack(side="right")
        self.v_apagado = None
        self.descripcion = ttk.Label(self.raiz, style="Suave.TLabel", wraplength=ancho, justify="left")
        self.descripcion.pack(fill="x", padx=self.px(16), pady=(self.px(2), self.px(6)))

        self.zona = ttk.Frame(self.raiz, height=self.px(76))
        self.zona.pack(fill="x", padx=self.px(16))
        self.zona.pack_propagate(False)
        self.p_musica = ttk.Frame(self.zona)
        self.fila_eq = ttk.Frame(self.p_musica)
        ttk.Label(self.fila_eq, text="Estilo").pack(side="left")
        self.estilo = ttk.Combobox(self.fila_eq, state="readonly", width=21, values=ESTILOS)
        self.estilo.current(c["estilo"])
        self.estilo.pack(side="left", padx=self.px(8))
        self.estilo.bind("<<ComboboxSelected>>", lambda ev: c.update(estilo=self.estilo.current()))
        self.deslizador(self.fila_eq, "Color", 0, 255, c["tono"], lambda v: c.update(tono=int(v)), 130)
        self.casilla(self.fila_eq, "Marcar picos", "picos")
        self.fila_mus = ttk.Frame(self.p_musica)
        self.casilla(self.fila_mus, "El fondo cambia con el momento del tema", "fondo_tema")
        self.deslizador(self.fila_mus, "Fondo", 0, 130, c["fondo"], lambda v: c.update(fondo=int(v)), 120)
        self.deslizador(self.fila_mus, "Sensibilidad", 0.5, 2.0, c["sensibilidad"], lambda v: c.update(sensibilidad=v), 120)
        self.p_tacto = ttk.Frame(self.zona)
        fila = ttk.Frame(self.p_tacto)
        fila.pack(anchor="w")
        self.casilla(fila, "Colores variados", "tacto_varios")
        self.deslizador(fila, "Color", 0, 255, c["tacto_tono"], lambda v: c.update(tacto_tono=int(v)), 120)
        self.deslizador(fila, "Fondo", 0, 130, c["tacto_fondo"], lambda v: c.update(tacto_fondo=int(v)), 120)
        self.deslizador(fila, "Velocidad", 0.4, 2.0, c["tacto_velocidad"], lambda v: c.update(tacto_velocidad=v), 120)
        ttk.Label(self.p_tacto, style="Suave.TLabel", text="El programa mira qué tecla del K530 tocás solo para ubicar la luz: no guarda ni manda nada.").pack(anchor="w", pady=(self.px(8), 0))
        self.p_texto = ttk.Frame(self.zona)
        ttk.Label(self.p_texto, text="Mensaje").pack(side="left")
        self.texto = tk.StringVar(value=c["texto"])
        self.texto.trace_add("write", lambda *a: c.update(texto=self.texto.get()))
        ttk.Entry(self.p_texto, textvariable=self.texto, width=50).pack(side="left", padx=self.px(8))
        self.p_pintar = ttk.Frame(self.zona)
        self.color = (0.0, 0.6, 1.0)
        self.muestra = tk.Label(self.p_pintar, width=6, bg="#0099ff", cursor="hand2")
        self.muestra.bind("<Button-1>", lambda ev: self.elegir_color())
        self.muestra.pack(side="left", padx=(0, self.px(8)), ipady=self.px(4))
        self.boton(self.p_pintar, "Pintar todo", lambda: self.todo(self.color)).pack(side="left", padx=self.px(4))
        self.boton(self.p_pintar, "Borrar todo", lambda: self.todo(None)).pack(side="left", padx=self.px(4))
        self.p_juego = ttk.Frame(self.zona)
        self.boton(self.p_juego, "Empezar de nuevo", self.reiniciar).pack(side="left")
        ttk.Label(self.p_juego, style="Suave.TLabel", text="Se juega con el teclado o haciendo clic en las teclas de arriba. Al terminar, Espacio vuelve a empezar.").pack(side="left", padx=self.px(12))
        self.p_propio = ttk.Frame(self.zona)
        self.boton(self.p_propio, "Editar", self.editar).pack(side="left")
        ttk.Label(self.p_propio, style="Suave.TLabel", text="Al guardar el archivo, el modo se actualiza solo.").pack(side="left", padx=self.px(12))

        pie = ttk.Frame(self.raiz)
        pie.pack(fill="x", padx=self.px(16), pady=(self.px(4), 0))
        ttk.Label(pie, text="Escuchar").pack(side="left")
        self.salida = ttk.Combobox(pie, state="readonly", width=42, values=[PREDETERMINADA], postcommand=self.listar_salidas)
        self.salida.set(c["salida"] or PREDETERMINADA)
        self.salida.pack(side="left", padx=self.px(8))
        self.salida.bind("<<ComboboxSelected>>", lambda ev: self.cambiar_salida())
        ttk.Label(pie, text="En silencio").pack(side="left", padx=(self.px(6), 0))
        self.silencio = ttk.Combobox(pie, state="readonly", width=14, values=SILENCIO)
        self.silencio.current(c["en_silencio"])
        self.silencio.pack(side="left", padx=self.px(8))
        self.silencio.bind("<<ComboboxSelected>>", lambda ev: c.update(en_silencio=self.silencio.current()))
        self.momento = ttk.Label(pie, style="Suave.TLabel")
        self.momento.pack(side="right")
        self.inicio = tk.BooleanVar(value=instalacion.inicia_con_windows())
        ultima = ttk.Frame(self.raiz)
        ultima.pack(fill="x", padx=self.px(16), pady=(self.px(8), self.px(14)))
        self.estado = ttk.Label(ultima, style="Suave.TLabel", wraplength=ancho - self.px(190), justify="left")
        self.estado.pack(side="left", anchor="n")
        opciones = ttk.Frame(ultima)
        opciones.pack(side="right", anchor="n")
        ttk.Checkbutton(opciones, text="Iniciar con Windows", variable=self.inicio, command=self.cambiar_inicio).pack(anchor="w")
        self.solo = tk.BooleanVar(value=c["actualizar"])
        ttk.Checkbutton(opciones, text=f"Actualizar solo (v{rutas.VERSION})", variable=self.solo, command=lambda: c.update(actualizar=self.solo.get())).pack(anchor="w")

    def deslizador(self, donde, texto, a, b, valor, accion, largo):
        ttk.Label(donde, text=texto).pack(side="left", padx=(self.px(14), self.px(6)))
        ttk.Scale(donde, from_=a, to=b, length=self.px(largo), value=valor, command=lambda v: accion(float(v))).pack(side="left")

    def casilla(self, donde, texto, clave):
        v = tk.BooleanVar(value=self.motor.cfg[clave])
        b = ttk.Checkbutton(donde, text=texto, variable=v, command=lambda: self.motor.cfg.update({clave: v.get()}))
        b.variable = v
        b.pack(side="left", padx=(self.px(14) if clave == "picos" else 0, 0))

    # ----- elegir modos -----
    def ver_grupo(self, grupo):
        self.grupo = grupo
        for g, b in self.pestanas.items():
            b.configure(bg=ACENTO if g == grupo else PANEL)
        for w in self.caja.winfo_children():
            w.destroy()
        self.botones, self.listados = {}, self.motor.nombres(grupo)
        for i in range(5):
            self.caja.columnconfigure(i, weight=1, uniform="modos")
        for i, n in enumerate(self.listados[:14 if grupo == PROPIOS else 15]):
            self.botones[n] = self.boton(self.caja, n, lambda n=n: self.elegir(n))
            self.botones[n].grid(row=i // 5, column=i % 5, sticky="ew", padx=self.px(3), pady=self.px(3))
        if grupo == PROPIOS:
            i = min(14, len(self.listados))
            self.boton(self.caja, "+ Nuevo modo", self.nuevo).grid(row=i // 5, column=i % 5, sticky="ew", padx=self.px(3), pady=self.px(3))
        self.marcar()

    def marcar(self):
        for n, b in self.botones.items():
            b.configure(bg=ACENTO if n == self.motor.cfg["modo"] else PANEL)

    def elegir(self, nombre):
        m, f = self.motor, self.motor.ficha(nombre)
        m.cfg["modo"], m.pausado = nombre, False
        self.cerrar_apagado()  # sus controles muestran los valores del modo anterior
        m.reiniciar()
        self.apretadas.clear()
        grupo = m.grupo_de(nombre)
        if grupo != JUEGOS:
            m.cfg["ultimo_modo"] = nombre
        self.nombre["text"] = nombre
        self.descripcion["text"] = f.descripcion if f else FIJOS[nombre]
        for p in (self.p_musica, self.p_tacto, self.p_texto, self.p_pintar, self.p_juego, self.p_propio, self.fila_eq, self.fila_mus):
            p.pack_forget()
        if grupo == MUSICA:
            if nombre == ECUALIZADOR:
                self.fila_eq.pack(anchor="w", pady=(0, self.px(8)))
            self.fila_mus.pack(anchor="w")
            self.p_musica.pack(anchor="w")
        elif nombre == PINTADO:
            self.p_pintar.pack(anchor="w")
        elif f and f.usa_texto:
            self.p_texto.pack(anchor="w")
        elif grupo == TACTO:
            self.p_tacto.pack(anchor="w")
        elif grupo in (JUEGOS, PROPIOS):
            (self.p_juego if grupo == JUEGOS else self.p_propio).pack(anchor="w")
        self.marcar()
        self.mostrar_apagado()
        if grupo == JUEGOS:
            self.lienzo.focus_set()

    # ----- apagado por falta de uso -----
    def mostrar_apagado(self):
        """Actualiza el botón, y la ventana de ajustes si está abierta."""
        modo = self.motor.cfg["modo"]
        if self.motor.grupo_de(modo) == JUEGOS:
            self.b_apagado.pack_forget()
            self.cerrar_apagado()
            return
        a = self.motor.apagado_de(modo)
        self.b_apagado["text"] = f"Al apagarse: {a['efecto']}, a los {a['espera']:.0f} s" if a["activo"] else "No se apaga solo"
        self.b_apagado.pack(side="right")
        if self.v_apagado:
            self.t_apagado["text"] = modo
            self.a_activo.set(a["activo"])
            for n, b in self.b_efectos.items():
                b.configure(bg=ACENTO if n == a["efecto"] else PANEL)
            for clave, (barra, numero, formato) in self.a_barras.items():
                numero["text"] = formato(a[clave])

    def cambiar_apagado(self, probar=False, **cambios):
        self.motor.ajustar_apagado(self.motor.cfg["modo"], **cambios)
        self.mostrar_apagado()
        if probar:
            self.motor.probar_apagado()

    def cerrar_apagado(self):
        if self.v_apagado:
            self.v_apagado.destroy()
            self.v_apagado = None

    def ver_apagado(self):
        if self.v_apagado:
            self.v_apagado.lift()
            return
        v = self.v_apagado = tk.Toplevel(self.raiz, bg=FONDO)
        v.title("Al apagarse")
        v.resizable(False, False)
        v.transient(self.raiz)
        v.protocol("WM_DELETE_WINDOW", self.cerrar_apagado)
        m, actual = self.px(18), self.motor.apagado_de(self.motor.cfg["modo"])
        self.t_apagado = ttk.Label(v, style="Titulo.TLabel")
        self.t_apagado.pack(anchor="w", padx=m, pady=(m, 0))
        ttk.Label(v, style="Suave.TLabel", text="Este ajuste es solo para este modo. Con música sonando, los modos de música no se apagan.").pack(anchor="w", padx=m)
        self.a_activo = tk.BooleanVar()
        ttk.Checkbutton(v, text="Apagar las luces si no toco el teclado", variable=self.a_activo, command=lambda: self.cambiar_apagado(activo=self.a_activo.get())).pack(anchor="w", padx=m, pady=(self.px(12), 0))
        general = ttk.Frame(v)
        general.pack(anchor="w", padx=m, pady=(self.px(4), self.px(12)))
        self.casilla(general, "Apagarlas apenas bloqueo Windows (vale para todos los modos)", "al_bloquear")
        caja = ttk.Frame(v)
        caja.pack(fill="x", padx=m)
        self.b_efectos = {}
        for i, n in enumerate(EFECTOS):
            caja.columnconfigure(i % 4, weight=1, uniform="efectos")
            self.b_efectos[n] = self.boton(caja, n, lambda n=n: self.cambiar_apagado(probar=True, efecto=n))
            self.b_efectos[n].grid(row=i // 4, column=i % 4, sticky="ew", padx=self.px(3), pady=self.px(3))
        ajustes = ttk.Frame(v)
        ajustes.pack(anchor="w", padx=m, pady=self.px(12))
        self.a_barras = {}
        filas = (("espera", "Esperar", 3, 120, 0, lambda s: f"{s:.0f} segundos"), ("dura", "Duración del efecto", 0.4, 6, 1, lambda s: f"{s:.1f} segundos".replace(".", ",")))
        for i, (clave, texto, desde, hasta, decimales, formato) in enumerate(filas):
            ttk.Label(ajustes, text=texto).grid(row=i, column=0, sticky="w", pady=self.px(4))
            numero = ttk.Label(ajustes, style="Suave.TLabel", width=14)
            barra = ttk.Scale(ajustes, from_=desde, to=hasta, length=self.px(260), value=actual[clave],
                              command=lambda x, clave=clave, decimales=decimales: self.cambiar_apagado(**{clave: round(float(x), decimales)}))
            barra.grid(row=i, column=1, padx=self.px(12))
            numero.grid(row=i, column=2, sticky="w")
            self.a_barras[clave] = (barra, numero, formato)
        pie = ttk.Frame(v)
        pie.pack(fill="x", padx=m, pady=(0, m))
        self.boton(pie, "Probar", self.motor.probar_apagado).pack(side="left")
        self.boton(pie, "Usar en todos los modos", self.apagado_en_todos).pack(side="left", padx=self.px(8))
        self.a_aviso = ttk.Label(pie, style="Suave.TLabel")
        self.a_aviso.pack(side="left")
        self.boton(pie, "Listo", self.cerrar_apagado).pack(side="right")
        self.mostrar_apagado()
        v.geometry(f"+{self.raiz.winfo_rootx() + self.px(60)}+{self.raiz.winfo_rooty() + self.px(310)}")

    def apagado_en_todos(self):
        self.motor.apagado_en_todos(self.motor.cfg["modo"])
        self.a_aviso["text"] = "Copiado a todos"
        self.raiz.after(2500, lambda: self.v_apagado and self.a_aviso.configure(text=""))

    def reiniciar(self):
        self.motor.reiniciar()
        self.lienzo.focus_set()

    # ----- teclas de los juegos: solo se leen con esta ventana al frente -----
    def jugando(self):
        return self.motor.grupo_de(self.motor.cfg["modo"]) == JUEGOS

    def foco(self, tiene):
        self.motor.con_foco = tiene
        if not tiene:
            for n in list(self.apretadas):
                self.motor.apretar(n, False)
            self.apretadas.clear()

    def tecla(self, ev, apretada):
        if not self.jugando():
            return None
        nombre = POR_VK.get(ev.keycode)
        if ev.keysym in ("Shift_L", "Shift_R"):
            nombre = "Shift" if ev.keysym == "Shift_L" else "ShiftD"
        elif nombre is None:
            nombre = FISICAS.get(ctypes.windll.user32.MapVirtualKeyW(ev.keycode, 0) & 0xFF)
        if nombre and apretada != (nombre in self.apretadas):  # descarta la repetición automática
            (self.apretadas.add if apretada else self.apretadas.discard)(nombre)
            self.motor.apretar(nombre, apretada)
        return "break"

    # ----- mouse -----
    def bajo_mouse(self, ev):
        ux, uy = (ev.x - self.margen) / self.u, (ev.y - self.margen) / self.u
        return next((k for k in self.motor.teclas if k.rect[0] <= ux < k.rect[0] + k.rect[2] and k.rect[1] <= uy < k.rect[1] + 1), None)

    def clic(self, ev):
        self.lienzo.focus_set()
        k = self.bajo_mouse(ev)
        f = self.motor.ficha(self.motor.cfg["modo"])
        if k and f and (f.es_juego or f.usa_teclas):
            self.con_mouse = k.nombre
            self.motor.apretar(k.nombre, True)
        else:
            self.pintar(ev, self.color)

    def suelta(self, ev):
        if getattr(self, "con_mouse", None):
            self.motor.apretar(self.con_mouse, False)
            self.con_mouse = None

    def arrastre(self, ev):
        self.pintar(ev, self.color)

    def pintar(self, ev, color):
        k = self.bajo_mouse(ev)
        if k and self.motor.cfg["modo"] == PINTADO:
            self.motor.cfg["pintado"] = {**self.motor.cfg["pintado"], str(k.led): color or (0, 0, 0)}

    def todo(self, color):
        self.motor.cfg["pintado"] = {str(k.led): color for k in self.motor.teclas} if color else {}

    def elegir_color(self):
        rgb, hexa = colorchooser.askcolor(self.muestra["bg"], parent=self.raiz)
        if rgb:
            self.color = tuple(x / 255 for x in rgb)
            self.muestra["bg"] = hexa

    # ----- modos propios -----
    def nuevo(self):
        nombre = simpledialog.askstring("Nuevo modo", "Nombre del modo:", parent=self.raiz)
        if not nombre or not nombre.strip():
            return
        nombre = nombre.strip().replace('"', "'").replace("\\", "/")
        archivo = os.path.join(rutas.MODOS_PROPIOS, (re.sub(r"\W+", "_", nombre.lower()).strip("_") or "modo") + ".py")
        if os.path.exists(archivo) or nombre in self.motor.nombres():
            messagebox.showerror("Nuevo modo", "Ya hay un modo con ese nombre.", parent=self.raiz)
            return
        with open(archivo, "w", encoding="utf8") as f:
            f.write(PLANTILLA.replace("{nombre}", nombre))
        self.motor.buscar_modos()
        self.ver_grupo(PROPIOS)
        self.elegir(nombre)
        self.editar()

    def editar(self):
        f = self.motor.ficha(self.motor.cfg["modo"])
        if f:
            subprocess.Popen(["notepad.exe", f.ruta])

    # ----- salida de audio -----
    def listar_salidas(self):
        self.salida["values"] = [PREDETERMINADA] + self.motor.captura.listar()

    def cambiar_salida(self):
        nombre = self.salida.get()
        self.motor.cfg["salida"] = "" if nombre == PREDETERMINADA else nombre
        self.motor.captura.elegir(self.motor.cfg["salida"])
        self.motor.guardar()

    # ----- ícono junto al reloj -----
    def menu_bandeja(self):
        m, actual = self.motor, self.motor.cfg["modo"]
        grupos = [(texto, [(n, lambda n=n: self.desde_bandeja(n), n == actual) for n in m.nombres(g)]) for g, texto in GRUPOS if m.nombres(g)]
        return [("Abrir Luces K530", self.mostrar, False), None, *grupos, None,
                ("Pausar las luces", lambda: setattr(m, "pausado", not m.pausado), m.pausado),
                ("Iniciar con Windows", lambda: (self.inicio.set(not self.inicio.get()), self.cambiar_inicio()), instalacion.inicia_con_windows()),
                *([("Buscar actualizaciones", self.actualizador.pedir, False)] if self.actualizador.posible else []),
                None, ("Salir", self.salir, False)]

    def ultimo_modo(self):
        modo = self.motor.cfg.get("ultimo_modo")
        return modo if modo in self.motor.nombres() and self.motor.grupo_de(modo) != JUEGOS else ECUALIZADOR

    def desde_bandeja(self, nombre):
        self.motor.pausado = False
        self.ver_grupo(self.motor.grupo_de(nombre))
        self.elegir(nombre)
        if self.jugando():  # los juegos necesitan la ventana al frente
            self.mostrar()

    def mostrar(self):
        self.oculta = False
        self.raiz.deiconify()
        self.raiz.lift()
        self.raiz.focus_force()
        if self.jugando():
            self.lienzo.focus_set()

    def cerrar(self):
        """La X no apaga las luces: el programa sigue como ícono junto al reloj."""
        if not self.bandeja.viva:
            self.salir()
            return
        self.oculta = True
        self.cerrar_apagado()
        if self.jugando():  # sin ventana no se puede jugar: vuelve el último modo de luces
            modo = self.ultimo_modo()
            self.ver_grupo(self.motor.grupo_de(modo))
            self.elegir(modo)
        self.foco(False)
        self.raiz.withdraw()
        if not self.motor.cfg.get("aviso_bandeja"):
            self.motor.cfg["aviso_bandeja"] = True
            self.bandeja.aviso("Luces K530 sigue andando", "Quedó acá, junto al reloj. Clic para abrirlo; clic derecho para cambiar de modo o salir.")
        self.motor.guardar_si_cambio()

    def cambiar_inicio(self):
        try:
            instalacion.poner_inicio(self.inicio.get())
        except OSError as e:
            messagebox.showerror(TITULO, f"No pude cambiar el inicio con Windows: {e}", parent=self.raiz)
        self.inicio.set(instalacion.inicia_con_windows())

    # ----- refresco -----
    def refrescar(self):
        m = self.motor
        self.vueltas += 1
        while not self.bandeja.pedidos.empty():
            pedido = self.bandeja.pedidos.get()
            if pedido in ("salir", self.salir):
                self.salir()
                return
            (self.mostrar if pedido == "abrir" else pedido)()
        self.ver_actualizacion()
        if self.vueltas % 60 == 0:
            m.guardar_si_cambio()
            self.bandeja.ayuda(f"{TITULO} · " + ("en pausa" if m.pausado else m.cfg["modo"]))
        if self.oculta:
            self.raiz.after(100, self.refrescar)
            return
        for (r, t), (cr, cg, cb) in zip(self.dibujos, m.colores):
            self.lienzo.itemconfigure(r, fill="#%02x%02x%02x" % (int(cr * 255), int(cg * 255), int(cb * 255)))
            self.lienzo.itemconfigure(t, fill="#111" if cr * 0.3 + cg * 0.6 + cb * 0.1 > 0.45 else "#7d8596")
        if self.listados != m.nombres(self.grupo):
            self.ver_grupo(self.grupo)
        if self.jugando():
            r = m.record(m.cfg["modo"])
            self.juego["text"] = m.estado_juego() + (f"      Récord: {r}" if r else "")
            self.lienzo.itemconfigure(self.pausa, text="" if m.con_foco else "En pausa: hacé clic acá para seguir")
        else:
            self.juego["text"] = m.estado_juego()
            self.lienzo.itemconfigure(self.pausa, text="")
        self.momento["text"] = f"Tema: {m.audio.momento.nombre}" if m.captura.sonando and m.audio.momento.numero else ""
        partes = ["Teclado conectado" if m.teclado.conectado else "Solo vista previa: no encuentro un K530 con el firmware de luces conectado por cable"]
        partes.append("Audio: " + (m.captura.error or m.captura.nombre) + ("" if m.captura.sonando else " (en silencio)"))
        lineas = ["   ·   ".join(partes)]
        if m.pausado:
            lineas.append("Luces en pausa: se reanudan desde el ícono junto al reloj o eligiendo un modo")
        if m.captura.falta:
            lineas.append(f"«{m.captura.elegida}» no está conectada: escucho la predeterminada")
        if m.error_modo:
            lineas.append("Error en el modo: " + m.error_modo)
        self.estado["text"] = "\n".join(lineas)
        self.raiz.after(33, self.refrescar)

    def ver_actualizacion(self):
        """Con la ventana cerrada la versión nueva se instala sola; con la ventana abierta aparece un botón."""
        a = self.actualizador
        while a.avisos:
            self.bandeja.aviso(*a.avisos.pop(0))
        if a.puede_sola and (self.oculta and not self.motor.bloqueado or a.a_pedido):
            self.motor.guardar_si_cambio()
            a.instalar(visible=not self.oculta)
        se_ve = bool(self.b_nueva.winfo_manager())
        if a.lista and not self.oculta:
            self.b_nueva["text"] = "Actualizando…" if a.instalando else f"Actualizar a la {a.lista}"
            if not se_ve:
                self.b_nueva.pack(side="right")
        elif se_ve:
            self.b_nueva.pack_forget()

    def salir(self):
        self.bandeja.cerrar()
        self.motor.cerrar()
        self.raiz.destroy()


def unica():
    """Si ya está abierto, trae esa ventana al frente en vez de abrir otra: dos a la vez se pelearían por el teclado."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    unica.mutex = k.CreateMutexW(None, False, "Luces K530 abierto")
    if ctypes.get_last_error() != 183:
        return True
    if "--minimizado" not in sys.argv:
        avisar_a_la_abierta("abrir")
    return False


def diagnostico(destino):
    """Revisa que esté todo sin abrir la ventana, y lo deja escrito en un archivo."""
    m = Motor()
    m.arrancar()
    time.sleep(2.5)
    datos = {"version": rutas.VERSION, "instalado": rutas.INSTALADO, "teclado": m.teclado.conectado, "audio": m.captura.nombre, "error_audio": m.captura.error,
             "salidas": m.captura.salidas, "cuadros_por_segundo": round(m.fps), "modos": {g: m.nombres(g) for g, _ in GRUPOS},
             "errores": [f.error for f in m.fichas.values() if f.error]}
    m.cerrar()
    with open(destino, "w", encoding="utf8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


def principal():
    if "--desinstalar" in sys.argv:
        return instalacion.desinstalar(silencioso="--silencioso" in sys.argv)
    if "--diagnostico" in sys.argv:
        return diagnostico(sys.argv[sys.argv.index("--diagnostico") + 1])
    if not unica():
        return None
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LucesK530")
    except (AttributeError, OSError):
        pass  # Windows viejo: se ve igual, solo menos nítido
    raiz = tk.Tk()
    raiz.withdraw()
    App(raiz, oculta="--minimizado" in sys.argv)
    raiz.mainloop()
    return None


if __name__ == "__main__":
    principal()
