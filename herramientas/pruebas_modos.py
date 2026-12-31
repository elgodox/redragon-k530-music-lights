"""Corre cada modo y juego sin teclado: que no fallen, que se vean, que reaccionen a la música y que los juegos se puedan ganar y perder."""
import os, random, sys, tempfile, time, glob
CARPETA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "luces")); sys.path.insert(0, CARPETA)
os.environ["K530_DATOS"] = tempfile.mkdtemp()
import numpy as np, rutas
from audio import Analizador, N_FFT
from motor import Ficha, JUEGOS, MUSICA, TACTO, UNICOS
from teclado import cargar_teclas
from utiles import LUGAR, vecinas
T = cargar_teclas(); SR = 48000; R = np.random.default_rng(3); random.seed(4)
t = np.arange(SR * 12) / SR; f = t % 0.5
X = 0.5 * np.exp(-f * 14) * np.sin(2 * np.pi * (52 * f + 8 * (1 - np.exp(-f * 28)))) + 0.05 * np.sin(2 * np.pi * 330 * t) * (1 + np.sin(t)) + 0.06 * R.standard_normal(t.size) * np.exp(-(t % 0.25) * 30)
def correr(ficha, seg, sonido, fps=40, cada=None):
    an, buf, m, sal, n = Analizador(SR), np.zeros((N_FFT, 2)), ficha.clase() if ficha.clase else ficha.modulo, [], SR // fps; t0 = time.perf_counter()
    for i in range(int(seg * fps)):
        if sonido:
            tr = np.repeat(X[i * n:(i + 1) * n, None], 2, 1); buf = np.concatenate((buf[n:], tr)); an.procesar(buf.mean(1), 1 / fps, buf, n)
        else: an.procesar(None, 1 / fps)
        if cada: cada(m, i / fps)
        c = m.cuadro(i / fps, T, an); assert len(c) == 61 and all(len(x) == 3 and all(np.isfinite(x)) for x in c), ficha.nombre
        sal.append(np.clip(np.array(c, float), 0, 1))
    return np.array(sal), m, an, (time.perf_counter() - t0) / len(sal) * 1000
fallas = 0
for carpeta, g in ((rutas.MODOS, UNICOS), (rutas.JUEGOS, JUEGOS)):
    for r in sorted(glob.glob(carpeta + "/*.py")):
        F = Ficha(r, g)
        try:
            assert not F.error, F.error; assert F.descripcion, "sin descripción"
            con, m, an, ms = correr(F, 8, True); sin, *_ = correr(F, 5, False)
            br, cambio, mudo = con[80:].max((1, 2)).mean(), np.abs(np.diff(con[80:], axis=0)).mean() * 1000, sin[80:].mean()
            print("%-9s %-22s brillo %.2f  movimiento %5.1f  medio c/música %.3f  en silencio %.3f  %.2f ms" % (F.grupo, F.nombre, br, cambio, con[80:].mean(), mudo, ms))
            assert br > 0.25 or F.nombre in ("Reflejos", "Buscaminas", "Espejo de pantalla", "Estado de la PC"), "casi no se ve"; assert ms < 12, "lento"
        except Exception as e: fallas += 1; print("FALLA", F.nombre, type(e).__name__, e)
NOMBRES = [k.nombre for k in T]
for r in sorted(glob.glob(rutas.TACTO + "/*.py")):  # modos que reaccionan al tocar
    F = Ficha(r, TACTO)
    try:
        assert not F.error, F.error; assert F.descripcion and F.usa_teclas
        def toques(lista): return lambda m, t: [m.tecla(n, a) for x, n, a in lista if abs(x - t) < 0.0126]
        quieto, *_ = correr(F, 2, False)
        uno, *_ = correr(F, 14, False, cada=toques([(1.0, "G", True), (1.1, "G", False)]))
        cambio = np.abs(uno[41:70] - (quieto[41:70])).max((1, 2)); alcance = (np.abs(uno[41:90] - uno[38]).max((0, 2)) > 0.15).sum()
        rapido = [(1 + i * 0.05, random.choice(NOMBRES), True) for i in range(120)]; rapido += [(x + 0.1, n, False) for x, n, _ in rapido]
        *_, ms = correr(F, 8, False, cada=toques(rapido))
        varias, m, *_ = correr(F, 6, False, cada=toques([(1, n, True) for n in "QPZ/FH"] + [(3, n, False) for n in "QPZ/FH"]))
        assert not m.apretadas and len(m.toques) <= 25
        fin = np.abs(uno[-1] - quieto[-1]).max() if F.nombre not in ("Balde de pintura", "Negativo", "Estanque") else 0
        print("tacto     %-20s reacción %.2f en %2.0f ms  alcanza %2d teclas  varias juntas %.2f  queda %.2f  tipeo rápido %.1f ms" % (F.nombre, cambio.max(), (np.argmax(cambio > 0.15) + 1) * 25, alcance, varias[45:75].mean(), fin, ms))
        assert cambio[:3].max() > 0.15, "no reacciona en el momento"; assert fin < 0.05, "no se apaga"; assert ms < 12, "lento"
    except Exception as e: fallas += 1; print("FALLA", F.nombre, type(e).__name__, e)
J = {F.nombre: F for F in (Ficha(r, JUEGOS) for r in glob.glob(rutas.JUEGOS + "/*.py"))}
def ver(n, c): print("  %-16s %s" % (n, "ok" if c else "FALLA")); return 0 if c else 1
# Se pierde solo si nadie juega, y se reinicia con Espacio
_, m, *_ = correr(J["Cazatopos"], 12, False); fallas += ver("topos: perder", m.terminado and m.puntos == 0)
m.tecla("Espacio", True); fallas += ver("reiniciar", not m.terminado and m.vidas == 3)
_, m, *_ = correr(J["Cazatopos"], 30, False, cada=lambda m, t: m.blanco and not m.trampa and m.t - m.desde > 0.2 and m.tecla(m.blanco, True)); fallas += ver("topos: jugar bien", m.puntos > 15 and m.vidas == 3)
def vibora(m, t):  # bot: va hacia la comida
    if m.terminado: return
    (c, f), (a, b) = m.cuerpo[0], m.comida
    m.tecla("D" if c < a else "A" if c > a else "S" if f < b else "W", True)
_, m, *_ = correr(J["Viborita"], 60, False, cada=vibora); fallas += ver("viborita: come (%d)" % m.puntos, m.puntos >= 3)
Z = {0: "Q", 1: "R", 2: "Y", 3: "O"}; ult = [0]
def simon(m, t):
    if not m.mostrando and not m.terminado and m.t - ult[0] > 0.3: ult[0] = m.t; m.tecla(Z[m.secuencia[m.paso]], True)
_, m, *_ = correr(J["Simón"], 40, False, cada=simon); fallas += ver("simón: %d rondas" % m.puntos, m.puntos >= 5 and not m.terminado)
_, m, *_ = correr(J["Simón"], 4, False, cada=lambda m, t: not m.mostrando and not m.terminado and m.tecla(Z[(m.secuencia[0] + 1) % 4], True)); fallas += ver("simón: error", m.terminado)
_, m, *_ = correr(J["Pong"], 40, False); fallas += ver("pong: perder", m.terminado and not m.gano and m.goles[1] == 5)
_, m, *_ = correr(J["Pong"], 60, False, cada=lambda m, t: m.hacia == 0 and not m.marcador and not m.terminado and abs(m.t - m.llega) < 0.03 and m.tecla("1QAZ"[m.fila_b], True)); fallas += ver("pong: peloteo %d, %s" % (m.puntos, m.goles), m.goles[1] == 0 and m.puntos > 8)
C = "CVM,"
_, m, *_ = correr(J["Ritmo"], 12, True, cada=lambda m, t: [m.tecla(C[n[0]], True) for n in list(m.notas) if abs(n[1] - m.t) < 0.02]); fallas += ver("ritmo: %d puntos, combo %d" % (m.puntos, m.combo), m.combo > 10 and m.energia == 1)
_, m, an, _ = correr(J["Ritmo"], 12, True); fallas += ver("ritmo: perder, período %.2f" % (an.periodo or 0), abs((an.periodo or 0) - 0.5) < 0.03 and m.energia < 0.5)
def minas(m, t):
    if m.cerca is None or m.terminado or int(t * 40) % 4: return
    if m.minas is None: m.tecla("G", True); return
    q = [n for n in LUGAR if n not in m.minas and n not in m.abiertas]; q and m.tecla(q[0], True)
_, m, *_ = correr(J["Buscaminas"], 6, False, cada=minas); fallas += ver("buscaminas: ganar", m.terminado and m.gano)
_, m, *_ = correr(J["Buscaminas"], 6, False, cada=lambda m, t: m.cerca and not m.exploto and not m.terminado and m.tecla("G" if m.minas is None else next(iter(m.minas)), True)); fallas += ver("buscaminas: perder", m.terminado and not m.gano)
V = vecinas(T, LUGAR); fallas += ver("vecinas de S: " + "".join(sorted(V["S"])), sorted(V["S"]) == sorted("WEADZX"))
import itertools
def luces(m, t):  # busca la solución de a dos toques en el nivel 1
    if m.cerca and m.prendidas and not m.festejo and m.nivel == 1:
        for a, b in itertools.combinations(LUGAR, 2):
            if m.prendidas == ({a, *V[a]} ^ {b, *V[b]}): m.tecla(a, True); m.tecla(b, True); return
_, m, *_ = correr(J["Apagá las luces"], 4, False, cada=luces); fallas += ver("apagar: pasa de nivel", m.nivel >= 2 and m.puntos >= 1)
_, m, *_ = correr(J["Reflejos"], 30, False, cada=lambda m, t: not m.terminado and m.t >= m.sale + 0.25 and m.tecla(m.blanco, True)); fallas += ver("reflejos: %d ms" % m.puntos, m.terminado and m.gano and 240 < m.puntos < 320)
print("TODO OK" if not fallas else f"{fallas} FALLAS"); sys.exit(bool(fallas))
