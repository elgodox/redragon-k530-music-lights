"""Hace las imágenes de la guía con el motor de verdad y un sonido inventado, sin usar el teclado ni el audio de la PC.

Uso: imagenes.py [carpeta]   (por omisión, docs/img)
"""
import ctypes
import os
import random
import sys
import tempfile
from ctypes import wintypes as w

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(RAIZ, "docs", "img")
sys.path.insert(0, os.path.join(RAIZ, "luces"))
os.environ["K530_DATOS"] = tempfile.mkdtemp()
ctypes.windll.shcore.SetProcessDpiAwareness(1)

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import motor as M
from apagados import EFECTOS
from audio import N_FFT, Analizador

SR, FPS = 48000, 20
random.seed(7)
azar = np.random.default_rng(7)
t = np.arange(SR * 16) / SR
golpe = t % 0.5
SONIDO = (0.55 * np.exp(-golpe * 12) * np.sin(2 * np.pi * (50 * golpe + 8 * (1 - np.exp(-golpe * 28))))
          + sum(0.07 * np.sin(2 * np.pi * f * t) * (0.5 + 0.5 * np.sin(2 * np.pi * r * t + f)) for f, r in ((220, 0.7), (440, 1.1), (880, 0.9), (1760, 1.7), (3300, 1.3)))
          + 0.09 * azar.standard_normal(t.size) * np.exp(-((t + 0.25) % 0.5) * 22))


class Captura:
    sr, nombre, error, falta, elegida, sonando, silencio, total = SR, "Parlantes", None, False, "", True, 0, 0
    n = 0

    def ultimas(self):
        fin = max(N_FFT, self.n)
        return np.repeat(SONIDO[fin - N_FFT:fin, None], 2, 1)

    def listar(self):
        return []

    def cerrar(self):
        pass


class Teclado:
    conectado, error = True, None

    def conectar(self):
        return True

    def enviar(self, p):
        return True

    def cerrar(self):
        pass


def nuevo_motor(modo, **cfg):
    m = M.Motor(Captura(), Teclado())
    m.pulsaciones.activar = lambda si: None
    m.cfg.update(modo=modo, fondo=60, tacto_fondo=14, **cfg)
    return m


def cuadros(modo, seg, toques=(), previo=3.0):
    """Los colores de cada cuadro. toques: (segundo, tecla)."""
    m, an, dt, sal = nuevo_motor(modo), Analizador(SR), 1 / FPS, []
    m.audio = an
    ficha = m.ficha(modo)
    for i in range(int((previo + seg) * FPS)):
        m.captura.n = N_FFT + int((i + 1) * SR * dt)
        x = m.captura.ultimas()
        an.procesar(x.mean(axis=1), dt, x, int(SR * dt))
        ahora = i * dt - previo
        for s, tecla in toques:
            if abs(s - ahora) < dt / 2:
                m.apretar(tecla)
            if abs(s + 0.12 - ahora) < dt / 2:
                m.apretar(tecla, False)
        c = m.cuadro_modo(ficha, dt) if ficha else m.cuadro_eq(0)
        assert not m.error_modo, m.error_modo
        if m.grupo_de(modo) == M.MUSICA and getattr(ficha and ficha.modulo, "FONDO", True):
            c = m.con_fondo(c, dt)
        if ahora >= 0:
            sal.append(c)
    return m.teclas, sal


def fuente(n, fuerte=False):
    return ImageFont.truetype("seguisb.ttf" if fuerte else "segoeui.ttf", n)


def dibujar(teclas, colores, u=26, titulo=None):
    margen, arriba = u // 2, (u if titulo else 0)
    ancho, alto = 15 * u + 2 * margen, 5 * u + 2 * margen + arriba
    luz, tapa = Image.new("RGB", (ancho, alto), "#0d0f13"), None
    d = ImageDraw.Draw(luz)

    def caja(k, m):
        x, y, a = k.rect
        return [margen + x * u + m, arriba + margen + y * u + m, margen + (x + a) * u - m, arriba + margen + (y + 1) * u - m]

    for k, c in zip(teclas, colores):
        d.rectangle(caja(k, 0), fill=tuple(int(min(1, v) ** 0.75 * 190) for v in c))
    luz = luz.filter(ImageFilter.GaussianBlur(u * 0.16))
    d = ImageDraw.Draw(luz)
    for k, c in zip(teclas, colores):
        fuerte = tuple(int(16 + min(1, v) ** 0.6 * 225) for v in c)
        d.rounded_rectangle(caja(k, max(2, u // 11)), u // 7, fill=fuerte)
    if titulo:
        d.text((ancho / 2, margen + u * 0.25), titulo, fill="#eceef4", font=fuente(int(u * 0.62), True), anchor="mm")
    return luz


def grilla(partes, columnas, u):
    n = len(partes[0][2])
    sal = []
    for i in range(n):
        piezas = [dibujar(teclas, cc[i], u, titulo) for titulo, teclas, cc in partes]
        a, h = piezas[0].size
        lamina = Image.new("RGB", (a * columnas, h * -(-len(piezas) // columnas)), "#0d0f13")
        for j, p in enumerate(piezas):
            lamina.paste(p, (j % columnas * a, j // columnas * h))
        sal.append(lamina)
    return sal


def gif(nombre, laminas):
    paleta = Image.new("RGB", (laminas[0].width, laminas[0].height * 6))
    for j in range(6):
        paleta.paste(laminas[j * (len(laminas) - 1) // 5], (0, j * laminas[0].height))
    paleta = paleta.quantize(160, method=Image.Quantize.MEDIANCUT)
    cc = [x.quantize(palette=paleta, dither=Image.Dither.NONE) for x in laminas]
    archivo = os.path.join(SALIDA, nombre)
    cc[0].save(archivo, save_all=True, append_images=cc[1:], duration=1000 // FPS, loop=0, optimize=True)
    print(f"{nombre}: {laminas[0].size}, {len(cc)} cuadros, {os.path.getsize(archivo) / 1e6:.1f} MB")


def apagado(efecto, teclas, base):
    al_azar = [random.random() for _ in teclas]
    n, quieto = int(1.8 * FPS), int(0.6 * FPS)
    negro = [(0, 0, 0)] * len(teclas)
    return [base] * quieto + [EFECTOS[efecto](min(0.999, i / n), teclas, base, al_azar, (7.5, 2)) for i in range(n)] + [negro] * quieto


def ventana():
    import queue
    import tkinter as tk
    import app

    class Bandeja:
        viva = True

        def __init__(self, *a):
            self.pedidos = queue.Queue()

        def __getattr__(self, n):
            return lambda *a: None

    app.Bandeja = Bandeja
    raiz = tk.Tk()
    m = nuevo_motor("Pulso de graves")
    m.arrancar = lambda: None
    a = app.App(raiz, m)
    teclas, cc = cuadros("Pulso de graves", 1.0)
    m.colores, m.audio.momento.numero = cc[6], 0
    raiz.update()
    raiz.after(200, raiz.quit)
    raiz.mainloop()
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    for f in (u.GetDC, u.GetParent, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject):
        f.restype = ctypes.c_void_p
    h, q = ctypes.c_void_p(u.GetParent(ctypes.c_void_p(raiz.winfo_id()))), w.RECT()
    u.GetClientRect(h, ctypes.byref(q))
    ancho, alto = q.right, q.bottom
    dc = ctypes.c_void_p(u.GetDC(None))
    mem, mapa = ctypes.c_void_p(g.CreateCompatibleDC(dc)), ctypes.c_void_p(g.CreateCompatibleBitmap(dc, ancho, alto))
    g.SelectObject(mem, mapa)
    u.PrintWindow(h, mem, 3)  # solo esta ventana, no lo que haya detrás
    cab, datos = (ctypes.c_int32 * 10)(40, ancho, -alto, 1 | 32 << 16), ctypes.create_string_buffer(ancho * alto * 4)
    g.GetDIBits(mem, mapa, 0, alto, datos, cab, 0)
    Image.frombuffer("RGB", (ancho, alto), datos, "raw", "BGRX", 0, 1).save(os.path.join(SALIDA, "programa.png"), optimize=True)
    raiz.destroy()
    print("programa.png:", (ancho, alto))


if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    escribir = [(0.2, "G"), (0.9, "P"), (1.0, "Q"), (1.8, "Z"), (2.3, "9"), (3.0, "K")]
    gif("modos.gif", grilla([(n, *cuadros(n, 4, escribir)) for n in ("Ecualizador", "Pulso de graves", "Fuego musical", "Onda expansiva", "Aurora", "Código")], 3, 20))
    gif("al-tocar.gif", grilla([(n, *cuadros(n, 4, escribir)) for n in ("Balde de pintura", "Líneas de color", "Corriente", "Constelación", "Estanque", "Salpicadura")], 3, 20))
    teclas, cc = cuadros("Onda", 0.2)
    gif("apagados.gif", grilla([(e, teclas, apagado(e, teclas, cc[0])) for e in EFECTOS], 4, 15))
    ventana()
    sys.stdout.flush()
    os._exit(0)
