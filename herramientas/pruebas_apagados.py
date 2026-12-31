"""Revisa los efectos de apagado: arrancan sin saltos, terminan apagados y no hacen parpadear todo el teclado junto. Con una carpeta como argumento guarda una lámina."""
import os, random, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "luces")); os.environ["K530_DATOS"] = tempfile.mkdtemp()
import numpy as np
from apagados import EFECTOS
from colorsys import hsv_to_rgb
from teclado import cargar_teclas
T = cargar_teclas(); random.seed(3); azar = [random.random() for _ in T]; fallas = 0
lleno, tenue = [hsv_to_rgb(k.x * .8, 1, .8) for k in T], [(0, .02, .07)] * 61
for n, f in EFECTOS.items():
    t = time.perf_counter(); c = np.array([f(min(1, i / 72), T, lleno, azar, (4.7, 2)) for i in range(73)], float); ms = (time.perf_counter() - t) / 73 * 1000; d = np.array([f(i / 72, T, tenue, azar, (4.7, 2)) for i in range(73)], float)
    luz = c.max(2).mean(1); salto = np.abs(c[1] - np.array(lleno)).max(1).mean(); vaivenes = int((np.diff(np.sign(np.diff(luz)[np.abs(np.diff(luz)) > .10])) != 0).sum())
    bien = np.isfinite(c).all() and c[-1].max() == 0 and d[-1].max() == 0 and salto < .15 and vaivenes <= 2 and luz[66:].mean() < .25 and ms < 4 and luz[36] > .02
    fallas += not bien; print("%-15s arranque %.2f  a la mitad %.2f  final %.2f  vaivenes %d  %.1f ms %s" % (n, salto, luz[36], c[-1].max(), vaivenes, ms, "" if bien else "FALLA"))
if len(sys.argv) > 1:
    from PIL import Image, ImageDraw, ImageFont
    U = 15; W, H = 15 * U + 10, 5 * U + 8; ft = ImageFont.truetype("segoeui.ttf", 13); im = Image.new("RGB", (120 + 6 * W, len(EFECTOS) * H), (18, 20, 24)); g = ImageDraw.Draw(im)
    for j, (n, f) in enumerate(EFECTOS.items()):
        g.text((6, j * H + 30), n, (235, 235, 240), ft)
        for i, p in enumerate((.12, .3, .45, .6, .78, .92)):
            for k, c in zip(T, f(p, T, lleno, azar, (4.7, 2))): x, y, w = k.rect; X, Y = 120 + i * W + x * U, j * H + 4 + y * U; g.rectangle((X, Y, X + w * U - 2, Y + U - 2), fill=tuple(int(255 * min(1, max(0, v)) ** .6) for v in c))
    im.save(os.path.join(sys.argv[1], "apagados.png"))
print("TODO OK" if not fallas else f"{fallas} FALLAS"); sys.exit(bool(fallas))
