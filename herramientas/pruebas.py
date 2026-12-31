"""Pruebas sin teclado: análisis de audio, protocolo y motor con un teclado simulado."""
import os, sys, tempfile, time
import numpy as np
sys.path.insert(0, os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "luces"))
os.environ["K530_DATOS"] = tempfile.mkdtemp()
import motor as M, rutas
from audio import BANDAS, N_FFT, Analizador
from teclado import CMD_EQ, CMD_ESTILO, CMD_PIXELES, CMD_SOLTAR, cargar_teclas, paquete_eq, paquete_estilo, paquetes_pixeles

SR = 48000
def correr(an, señal, seg=1.0):
    paso = SR // 60; buf = np.zeros(N_FFT)
    for i in range(int(seg * 60)):
        t = np.arange(i * paso, (i + 1) * paso) / SR
        buf = np.concatenate((buf[paso:], señal(t))); an.procesar(buf, 1 / 60)
    return an.bandas.copy()

ref = Analizador(SR)
for i, f in enumerate(ref.centros):  # un tono en el centro de cada banda tiene que encender esa banda
    b = correr(Analizador(SR), lambda t: 0.3 * np.sin(2 * np.pi * f * t), 0.6)
    assert b.argmax() == i or (i < 3 and abs(int(b.argmax()) - i) <= 1), (i, f, b.round(2))
rng = np.random.default_rng(1)
niveles = []
for g in (0.5, 0.02):  # ganancia automática: a volumen bajo se tiene que ver parecido
    niveles.append(correr(Analizador(SR), lambda t: g * rng.standard_normal(t.size) * 0.3, 3).mean())
assert abs(niveles[0] - niveles[1]) < 0.12, niveles
an = Analizador(SR); correr(an, lambda t: 0.3 * np.sin(2 * np.pi * 200 * t), 0.5)
for _ in range(180): an.procesar(None, 1 / 60)
assert an.bandas.max() == 0 and an.picos.max() == 0
t0 = time.perf_counter()
for _ in range(300): an.procesar(rng.standard_normal(N_FFT), 1 / 60)
print("análisis: %.2f ms por cuadro" % ((time.perf_counter() - t0) / 300 * 1000))

teclas = cargar_teclas()
assert len(teclas) == 61 and len({k.led for k in teclas}) == 61
assert len(paquete_eq(np.ones(BANDAS), np.ones(BANDAS))) == 30
px = [(i, i + 1, i + 2) for i in range(63)]; ps = paquetes_pixeles(px); rec = {}
assert len(ps) == 7 and all(len(p) <= 32 for p in ps) and [bool(p[2] & 128) for p in ps] == [False] * 6 + [True]
for p in ps:
    for j in range(p[2] & 127): rec[p[1] + j] = tuple(p[3 + j * 3:6 + j * 3])
assert [rec[i] for i in range(63)] == px

class CapturaFalsa:
    sr, nombre, error, sonando, falta, elegida = SR, "simulada", None, True, False, ""
    @property
    def total(self): return int(time.monotonic() * SR)
    @property
    def silencio(self): return 0 if self.sonando else 99
    def ultimas(self):
        t = time.monotonic() + np.arange(N_FFT) / SR
        x = 0.3 * np.sin(2 * np.pi * 110 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 2 * t)) + 0.05 * rng.standard_normal(N_FFT)
        return np.repeat(x[:, None], 2, 1) if self.sonando else None
    def cerrar(self): pass
class TecladoFalso:
    conectado, error = True, None
    def __init__(self): self.p = []
    def conectar(self): return True
    def enviar(self, p): assert len(p) <= 32; self.p.append((time.monotonic(), p)); return True
    def cerrar(self): pass

cap, tec = CapturaFalsa(), TecladoFalso(); m = M.Motor(cap, tec); luz = lambda: max(max(c) for c in m.colores); prendidas = lambda: sum(max(c) > 0.4 for c in m.colores)
quieto = [0]; m.actividad.segundos = lambda: quieto[0]
m.cfg.update(modo=M.ECUALIZADOR, fondo_tema=False, fondo=0); m.arrancar()
time.sleep(2); eq = [t for t, p in tec.p if p[0] == CMD_EQ]
print("ecualizador: %.0f cuadros/s, demora máx. %.0f ms" % (len(eq) / 2, max(np.diff(eq)) * 1000))
assert 50 <= len(eq) / 2 <= 65 and tec.p[0][1][0] == CMD_ESTILO and max(max(c) for c in m.colores) > 0.5
m.cfg.update(fondo_tema=True, fondo=60); tec.p.clear(); time.sleep(3.2)  # con fondo del tema viaja el cuadro armado
assert sum(p[0] == CMD_PIXELES and p[2] & 128 > 0 for _, p in tec.p) > 100 and not any(p[0] == CMD_EQ for _, p in tec.p[8:])
apagadas = [c for c in m.colores if max(c) < 0.45]; assert apagadas and all(max(c) > 0.05 for c in apagadas), "el fondo tiene que iluminar las teclas vacías"
print("fondo del tema:", m.audio.momento.nombre, "golpes", m.audio.golpes)
cap.sonando = False; time.sleep(2.2); tec.p.clear(); time.sleep(0.5); f = sum(p[0] == CMD_PIXELES and p[2] & 128 > 0 for _, p in tec.p)
assert f > 8 and 0.08 < max(max(c) for c in m.colores) < 0.7, "en silencio queda la luz suave"
assert max(m.colores) == min(m.colores), "la luz es fija y pareja"
m.cfg["fondo_tema"] = False; time.sleep(0.3); assert max(max(c) for c in m.colores) > 0.08; m.cfg["fondo_tema"] = True
m.captura.__class__.silencio = property(lambda self: 0 if self.sonando else 99)
def quieta(seg): quieto[0] = seg; m._ultimo_toque = time.monotonic() - seg
assert m.apagado_de(M.ECUALIZADOR) == {"activo": True, "efecto": "Desvanecer", "espera": 10.0, "dura": 1.8}
quieta(11); time.sleep(2.4); assert luz() == 0, "se apaga si no se toca el teclado"
cap.sonando = True; time.sleep(0.8); assert luz() > 0.3, "con música no se apaga"; cap.sonando = False; time.sleep(3.5)
quieta(0); time.sleep(0.6); assert luz() > 0.08, "vuelve al tocarlo"
m.ajustar_apagado(M.ECUALIZADOR, activo=False); quieta(99); time.sleep(2.4); assert luz() > 0.08, "si se elige, no se apaga"
m.cfg["en_silencio"] = M.ONDA; time.sleep(0.5); assert luz() > 0.05; m.cfg["en_silencio"] = M.NADA; time.sleep(3.6); assert luz() < 0.02; m.cfg["en_silencio"] = M.FIJA

for nombre in ("Pintado a mano", "Onda", "Pulso de graves", "Viborita"):
    tec.p.clear(); cap.sonando = True; m.cfg["modo"] = nombre; time.sleep(1.0)
    f = sum(p[0] == CMD_PIXELES and p[2] & 128 > 0 for _, p in tec.p); print("modo %s: %d cuadros/s" % (nombre, f), m.error_modo or "")
    assert 35 <= f <= 43 and m.error_modo is None
roto = os.path.join(rutas.MODOS_PROPIOS, "zz_prueba.py")
try:  # un modo con errores no tiene que voltear el programa
    open(roto, "w").write("NOMBRE='Roto'\ndef cuadro(t,k,a): return 1/0\n"); time.sleep(1.3); m.cfg["modo"] = "Roto"; time.sleep(0.2)
    assert "ZeroDivisionError" in (m.error_modo or ""), m.error_modo; assert m._hilo.is_alive()
finally: os.remove(roto)
m.cfg.update(modo="Onda expansiva", tacto_fondo=0); time.sleep(0.4); assert m.pulsaciones.activas and max(max(c) for c in m.colores) == 0
m.apretar("G"); time.sleep(0.2); assert max(max(c) for c in m.colores) > 0.4 and m.error_modo is None, m.error_modo; m.apretar("G", False)
m.pausado = True; time.sleep(0.4); assert not m.pulsaciones.activas, "en pausa no escucha"; m.pausado = False; time.sleep(0.4); assert m.pulsaciones.activas
m.cfg["tacto_fondo"] = 40
assert [m.apagado_de(n)["efecto"] for n in ("Balde de pintura", "Negativo", "Estanque")] == ["Escurrir", "Onda final", "Desvanecer"] and all(m.apagado_de(n)["activo"] for n in ("Balde de pintura", "Negativo", "Estanque"))
assert not m.apagado_de("Onda expansiva")["activo"] and not m.apagado_de("Reloj")["activo"]
for nombre in ("Balde de pintura", "Negativo", "Estanque"):
    m.ajustar_apagado(nombre, espera=1.2, dura=1.0)
    m.cfg["modo"] = nombre; time.sleep(0.3); m.apretar("G"); time.sleep(0.9); assert luz() > 0.1, nombre
    time.sleep(1.6); assert luz() > 0.1, nombre + ": con una tecla apretada no se apaga"
    m.apretar("G", False); time.sleep(2.7); assert luz() == 0, nombre + ": se apaga del todo"
    m.apretar("P"); m.apretar("P", False); time.sleep(0.14); n = prendidas(); time.sleep(0.6); print("  %s: se apaga y vuelve (%d teclas al tocar, %d después)" % (nombre, n, prendidas())); assert luz() > 0.1
    assert nombre != "Balde de pintura" or n < 25 < prendidas(), "el color se derrama desde la tecla"
m.cfg["modo"] = "Onda"; quieta(99); time.sleep(0.5); assert luz() > 0.5, "los demás no se apagan si no se pide"
m.ajustar_apagado("Onda", activo=True, efecto="Tele vieja", espera=3, dura=0.5); m.cfg["modo"] = "Pintado a mano"; time.sleep(0.2); m.cfg["modo"] = "Onda"; time.sleep(0.3); quieta(99); time.sleep(0.9); assert luz() == 0, "pero cada uno se puede configurar"
quieta(0); time.sleep(0.4); assert luz() > 0.5; m.probar_apagado(); time.sleep(0.8); assert luz() == 0; time.sleep(1.2); assert luz() > 0.5, "probar muestra el efecto y vuelve"
m.apagado_en_todos("Onda"); assert m.apagado_de("Reloj")["efecto"] == m.apagado_de(M.ECUALIZADOR)["efecto"] == "Tele vieja" and "Viborita" not in m.cfg["apagado"]; m.cfg["apagado"].clear()
print("apagado por modo ok")
m.cfg["modo"] = "Aurora"; time.sleep(0.4); assert not m.pulsaciones.activas, "fuera de estos modos no escucha"; print("escucha solo cuando hace falta")
m.cfg["modo"] = "Viborita"; m.con_foco = False; time.sleep(0.2); t = m._t_modo; time.sleep(0.4); assert m._t_modo == t, "sin foco el juego queda en pausa"
tec.p.clear(); m.cfg["modo"] = "Pulso de graves"; cap.sonando = False; time.sleep(3); assert max(max(c) for c in m.colores) > 0.08 and not any(p[0] == CMD_SOLTAR for _, p in tec.p), "nunca suelta el teclado"
cap.sonando = True; time.sleep(1.2); assert m._calma < 0.05, "la luz suave se va con la música"
_c = m.con_calma; m.con_calma = lambda *a: 1 / 0; time.sleep(0.3); m.con_calma = _c; tec.p.clear(); time.sleep(1.6); assert len(tec.p) > 20 and m._hilo.is_alive(), "se recupera de una falla"
m.pausado = True; time.sleep(0.3); assert tec.p[-1][1][0] == CMD_SOLTAR and m.fps; m.pausado = False; m.cfg["modo"] = "Viborita"; time.sleep(0.2); t = m._t_modo
m.con_foco = True; m.apretar("S"); time.sleep(0.3); assert m._t_modo > t and not m.eventos
m.cerrar(); print("TODO OK")
