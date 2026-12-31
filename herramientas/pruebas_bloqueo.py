"""Bloqueo de Windows con teclado y sesión simulados: mira los paquetes que le llegan al teclado. Todos los casos corren a la vez."""
import ctypes, os, sys, tempfile, threading, time, traceback
import numpy as np
sys.path.insert(0, os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "luces"))
os.environ["K530_DATOS"] = tempfile.mkdtemp()
import motor as M, rutas
from audio import N_FFT
from sesion import Sesion
from teclado import CMD_EQ, CMD_PIXELES, CMD_SOLTAR
SR, rng = 48000, np.random.default_rng(1)

class Captura:
    sr, nombre, error, falta, elegida = SR, "simulada", None, False, ""
    def __init__(self, sonando): self.sonando = sonando
    total = property(lambda self: int(time.monotonic() * SR)); silencio = property(lambda self: 0 if self.sonando else 99)
    def ultimas(self):
        t = time.monotonic() + np.arange(N_FFT) / SR
        x = 0.3 * np.sin(2 * np.pi * 70 * t) * (np.sin(2 * np.pi * 2 * t) > 0) + 0.05 * rng.standard_normal(N_FFT)
        return np.repeat(x[:, None], 2, 1) if self.sonando else None
    def cerrar(self): pass
class Teclado:
    """Guarda lo mismo que guardaría el teclado: el último color de cada luz."""
    conectado, error = True, None
    def __init__(self): self.luces, self.tipos = [(0, 0, 0)] * 63, []
    def conectar(self): return True
    def enviar(self, p):
        self.tipos.append(p[0])
        if p[0] == CMD_PIXELES:
            for j in range(p[2] & 127): self.luces[p[1] + j] = tuple(p[3 + j * 3:6 + j * 3])
        return True
    def cerrar(self): pass
class Caso:
    def __init__(self, modo, sonando=False, activo=False, **cfg):
        self.tec = Teclado(); self.m = m = M.Motor(Captura(sonando), self.tec)
        self.ses = [False, False]; m.sesion.estado = lambda: tuple(self.ses)
        m.pulsaciones.activar = lambda si: None; m.actividad.segundos = lambda: 0
        m.cfg.update(modo=modo, tacto_fondo=40, **cfg)
        if m.grupo_de(modo) != M.JUEGOS: m.ajustar_apagado(modo, activo=activo, efecto="Brasas", espera=3.0, dura=1.0)
        m.arrancar(); time.sleep(1.2)
    brillo = property(lambda self: max(map(max, self.tec.luces)))
    def bloquear(self, si): self.ses[:] = [si, si]
    def tecla(self, *nn, a=True):
        for n in nn: self.m.pulsaciones._apretadas.add(n) if a else self.m.pulsaciones._apretadas.discard(n); self.m.apretar(n, a)
    def apagado_durante(self, seg, que):
        fin = time.monotonic() + seg
        while time.monotonic() < fin: assert self.brillo == 0, que; time.sleep(0.03)

def win_l():
    c = Caso("Onda expansiva", activo=True); assert c.brillo > 20
    c.tecla("Win", "L"); time.sleep(0.15); c.bloquear(True); time.sleep(0.6); assert c.brillo > 0, "se ve el efecto, no un corte"
    time.sleep(1.1); c.apagado_durante(4, "sigue apagado mientras está bloqueado"); assert not c.m._instancia.apretadas and not c.m.pulsaciones._apretadas
    c.bloquear(False); time.sleep(0.7); assert c.brillo > 20, "vuelve solo"; time.sleep(1.2); assert c.brillo > 20, "la espera empieza de cero"
    time.sleep(2.6); assert c.brillo == 0, "después se apaga por falta de uso, como siempre"
    c.tecla("L"); time.sleep(0.4); assert c.brillo > 100, "la L vuelve a andar"
def con_musica():
    c = Caso("Pulso de graves", True); c.bloquear(True); time.sleep(1.6); c.apagado_durante(2.5, "aunque haya música")
    c.bloquear(False); time.sleep(1); assert c.brillo > 20
def ecualizador_del_teclado():  # sin fondo del tema, las barras las dibuja el firmware
    c = Caso(M.ECUALIZADOR, True, fondo_tema=False, fondo=60); time.sleep(0.3); assert c.tec.tipos[-1] == CMD_EQ
    c.bloquear(True); time.sleep(1.6); c.tec.tipos.clear(); c.apagado_durante(2, "apagado"); assert c.tec.tipos and CMD_EQ not in c.tec.tipos
    c.bloquear(False); time.sleep(0.8); c.tec.tipos.clear(); time.sleep(0.4); assert c.tec.tipos and set(c.tec.tipos) == {CMD_EQ}, "vuelve a las barras del firmware"
def juego():
    c = Caso("Viborita"); time.sleep(3.2); assert c.brillo > 20, "un juego no se apaga por falta de uso"
    c.m.con_foco = False; c.bloquear(True); time.sleep(2.4); c.apagado_durante(1, "juego"); c.bloquear(False); c.m.con_foco = True; time.sleep(0.8); assert c.brillo > 20
def casilla_sacada():
    c = Caso("Onda expansiva", activo=True, al_bloquear=False); c.tecla("Win", "L"); time.sleep(0.15); c.bloquear(True)
    time.sleep(2); assert c.brillo > 20, "no se apaga en el momento"; time.sleep(3); assert c.brillo == 0, "pero sí a su tiempo"
def nunca_se_apaga():
    c = Caso("Aurora", al_bloquear=False); c.bloquear(True); time.sleep(5); assert c.brillo > 20
def en_pausa():
    c = Caso("Onda"); c.m.pausado = True; time.sleep(0.4); assert c.tec.tipos[-1] == CMD_SOLTAR
    c.tec.tipos.clear(); c.bloquear(True); time.sleep(1.5); c.bloquear(False); time.sleep(0.5); assert not c.tec.tipos, "en pausa no se le manda nada"
def pintura():
    c = Caso("Balde de pintura", activo=True); c.tecla("G"); time.sleep(0.2); c.tecla("G", a=False); time.sleep(1); antes = list(c.tec.luces)
    c.bloquear(True); time.sleep(1.5); c.apagado_durante(1, "balde"); c.bloquear(False); time.sleep(0.8)
    assert np.abs(np.array(antes, int) - np.array(c.tec.luces, int)).mean() < 12 and c.brillo > 60, "la pintura vuelve como estaba"
def permiso_de_administrador():
    c = Caso("Onda expansiva", activo=True); c.tecla("Enter"); time.sleep(0.2); c.ses[:] = [False, True]; time.sleep(1); assert c.brillo > 20, "tapar el escritorio no es bloquear"
    c.ses[:] = [False, False]; time.sleep(1); assert not c.m._instancia.apretadas; time.sleep(3.8); assert c.brillo == 0, "no queda trabada"

s, n = Sesion(), ctypes.c_uint32(); ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(n))
i = s.info(); assert i and i[0] == n.value and i[1] in (0, 1), i; print("Windows contesta: sesión %d, %s" % (i[0], "bloqueada" if i[1] == 0 else "desbloqueada"))
fallas = []
def correr(f):
    try: f(); print("  ok     ", f.__name__)
    except Exception as e: fallas.append(f); print("  FALLA  ", f.__name__, type(e).__name__, e, traceback.extract_tb(e.__traceback__)[1].lineno if len(traceback.extract_tb(e.__traceback__)) > 1 else "")
hh = [threading.Thread(target=correr, args=(f,)) for f in (win_l, con_musica, ecualizador_del_teclado, juego, casilla_sacada, nunca_se_apaga, en_pausa, pintura, permiso_de_administrador)]
[h.start() for h in hh]; [h.join() for h in hh]
r = open(os.path.join(rutas.DATOS, "registro.txt"), encoding="utf8").read(); assert "Windows bloqueado" in r and "Windows desbloqueado" in r and "falla" not in r, r[-600:]
print("FALLARON %d" % len(fallas) if fallas else "TODO OK"); sys.stdout.flush(); os._exit(bool(fallas))
