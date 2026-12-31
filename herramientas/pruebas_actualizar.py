"""Actualizaciones contra un GitHub simulado, e instalación en una carpeta de prueba. No toca el programa instalado ni sale a internet."""
import hashlib, http.server, json, os, re, sys, tempfile, threading, time, zipfile
sys.path.insert(0, os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "luces"))
T = tempfile.mkdtemp(); os.environ["K530_DATOS"] = os.path.join(T, "datos"); os.makedirs(os.environ["K530_DATOS"])
import actualizar as A, instalacion as I, instalador, rutas
OFICIALES = A.BAJADAS
rutas.VERSION = "2.8"
EXE = os.urandom(300_000); R = {}  # lo que contesta el servidor

class Servidor(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        R["pedidos"].append((self.path, dict(self.headers)))
        if R.get("cae"): self.send_error(503); return
        if self.path == "/viejo": self.send_response(301); self.send_header("Location", base + "/api"); self.end_headers(); return
        cuerpo = json.dumps(R["api"]).encode() if self.path == "/api" else R["archivo"]
        self.send_response(200); self.send_header("Content-Length", str(len(cuerpo))); self.end_headers(); self.wfile.write(cuerpo)
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Servidor); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"; A.API, BAJADAS = base + "/api", base + "/bajadas/"; A.BAJADAS = re.compile(re.escape(BAJADAS) + r"[\w./-]+")
def publicar(version="v2.9", archivo=EXE, **asset):
    a = {"name": A.ARCHIVO, "size": len(EXE), "digest": "sha256:" + hashlib.sha256(EXE).hexdigest(), "browser_download_url": BAJADAS + version + "/" + A.ARCHIVO, **asset}
    R.clear(); R.update(pedidos=[], archivo=archivo, api={"tag_name": version, "draft": False, "prerelease": False, "assets": [a]})
def nuevo(activado=True): return A.Actualizador(lambda: activado)
def bajados(): return [p for p, _ in R["pedidos"] if p != "/api"]
hecho = []
def ok(que): hecho.append(que); print("  ok ", que)

assert A.numeros("v2.10") > A.numeros("2.9") > A.numeros("v2.8.1") > A.numeros("2.8") and A.numeros("2.8") == A.numeros("v2.8.0") and A.numeros("beta") is None and A.numeros("../2.9") is None; ok("compara versiones")
publicar(); a = nuevo(); assert a.revisar() and a.lista == "2.9" and open(a._archivo, "rb").read() == EXE and a.puede_sola; ok("baja y comprueba la nueva")
privado = {"User-Agent", "Accept", "Host", "Accept-Encoding", "Connection"}; assert all(set(h) <= privado and h["User-Agent"] == "Luces-K530" for _, h in R["pedidos"]); ok("no manda datos del usuario")
R["pedidos"].clear(); assert nuevo().revisar() and not bajados(); ok("no baja dos veces lo mismo")
for v in ("v2.8", "v2.7", "2.8.0", "prueba"): publicar(v); a = nuevo(); assert a.revisar() and a.lista is None and not bajados(), v
ok("ignora versiones iguales, viejas o raras")
for campo in ("draft", "prerelease"): publicar(); R["api"][campo] = True; a = nuevo(); a.revisar(); assert a.lista is None
ok("ignora borradores y pruebas")
publicar(); A.API = base + "/viejo"; a = nuevo(); assert a.revisar() and a.lista == "2.9" and [p for p, _ in R["pedidos"]][:2] == ["/viejo", "/api"]; A.API = base + "/api"; ok("sigue al repositorio si cambia de nombre")
g = "https://github.com/"; bien = [g + "elgodox/" + n + "/releases/download/v2.9/" + A.ARCHIVO for n in ("luces-k530", "redragon-k530-music-lights", "otro.nombre")]
mal = [g + "otro/luces-k530/releases/download/v2.9/x.exe", g + "elgodox.otro/x/releases/download/v/x.exe", "http://github.com/elgodox/x/releases/download/v/x.exe", "https://github.com.otro.com/elgodox/x/releases/download/v/x.exe", g + "elgodox/x/raw/main/x.exe", g + "elgodox/x/releases/download/v/x.exe?a=@otro.com"]
assert all(map(OFICIALES.fullmatch, bien)) and not any(map(OFICIALES.fullmatch, mal)); ok("acepta solo publicaciones del mismo dueño")
def rechaza(que, **k):
    publicar("v3.0", **k); a = nuevo(); assert not a.revisar() and a.lista is None and not [x for x in os.listdir(A.CARPETA) if "3.0" in x], que; ok("rechaza: " + que)
rechaza("archivo cambiado", archivo=EXE[:-1] + b"x"); rechaza("archivo cortado", archivo=EXE[:1000]); rechaza("archivo más grande", archivo=EXE + b"x" * 90000)
rechaza("sin huella", digest=None); rechaza("huella mal escrita", digest="sha256:123"); rechaza("de otro repositorio", browser_download_url=base + "/otro/" + A.ARCHIVO); rechaza("sin instalador", name="otra.exe"); rechaza("peso absurdo", size=10**12)
publicar(); R["cae"] = True; a = nuevo(); assert not a.revisar() and not a.avisos; R["api"] = []; R.pop("cae"); assert not a.revisar(); ok("aguanta a GitHub caído o contestando cualquier cosa")
publicar(); a = nuevo(False); assert a.revisar() and not R["pedidos"] and a.lista is None; ok("con la casilla sacada no busca")
a.pedir(); a.revisar(); assert a.lista == "2.9" and a.puede_sola and a.avisos[0][0] == "Hay una versión nueva"; ok("pero sí si se lo piden")
quiere = [True]; a = A.Actualizador(lambda: quiere[0]); a.revisar(); quiere[0] = False; assert not a.puede_sola; ok("si se saca la casilla después de bajar, no instala")
llamadas = []; abrir = I.abrir; I.abrir = lambda *x: llamadas.append(x)
publicar("v2.9"); a = nuevo(); a.revisar(); assert a.instalar(False) and llamadas[-1][1:] == ("--actualizar",) and a.instalando and not a.instalar(False)
a = nuevo(); a.revisar(); assert a.puede_sola and a.instalar(True) and llamadas[-1][1:] == ("--actualizar", "--visible")
a = nuevo(); a.revisar(); assert a.lista and not a.puede_sola; a.pedir(); a.revisar(); assert a.puede_sola; ok("tras dos intentos fallidos solo insiste si se lo piden")
n = len(llamadas); open(a._archivo, "ab").write(b"x"); assert not a.instalar(False) and len(llamadas) == n and a.lista is None; ok("no ejecuta un instalador tocado")
rutas.VERSION = "2.9"; nuevo()._limpiar(); assert not os.path.exists(A.CARPETA); rutas.VERSION = "2.8"; ok("limpia lo que ya usó")
assert not nuevo().posible; ok("desde el código no se actualiza")

# Instalación: carpeta de prueba, sin accesos directos ni registro.
def paquete(texto):
    p = os.path.join(T, texto + ".zip")
    with zipfile.ZipFile(p, "w") as z: z.writestr("Luces K530.exe", texto); z.writestr("_internal/x.dll", texto)
    return p
c = os.path.join(T, "Luces K530"); leer = lambda: open(os.path.join(c, "Luces K530.exe")).read(); restos = lambda: [x for x in os.listdir(T) if x.endswith((".nueva", ".vieja"))]
I.instalar(paquete("v1"), "1", c, registrar=False); I.instalar(paquete("v2"), "2", c, registrar=False); assert leer() == "v2" and not restos(); ok("reemplaza la versión anterior")
f = open(os.path.join(c, "_internal", "x.dll")); threading.Timer(1.5, f.close).start(); t = time.time(); I.instalar(paquete("v3"), "3", c, registrar=False); assert leer() == "v3" and time.time() - t > 1; ok("espera si un archivo sigue en uso")
real = I._renombrar; I._renombrar = lambda de, a, espera=12: real(de, a, 0.5)
with open(os.path.join(c, "_internal", "x.dll")):
    try: I.instalar(paquete("v4"), "4", c, registrar=False); assert False
    except PermissionError: pass
assert leer() == "v3"; I.instalar(paquete("v4"), "4", c, registrar=False); assert leer() == "v4" and not restos(); ok("si está trabada queda la anterior, y después se puede")
def falla(de, a, espera=12):
    if de.endswith(".nueva"): raise PermissionError("simulado")
    real(de, a, 0.5)
I._renombrar = falla
try: I.instalar(paquete("v5"), "5", c, registrar=False); assert False
except PermissionError: pass
I._renombrar = real; assert leer() == "v4"; ok("si falla a mitad de camino, vuelve la anterior")
ajena = os.path.join(T, "ajena"); os.makedirs(ajena); open(os.path.join(ajena, "foto.jpg"), "w").close()
try: I._borrar_propia(ajena); assert False
except RuntimeError: assert os.path.exists(os.path.join(ajena, "foto.jpg"))
ok("no toca carpetas ajenas")

# El instalador, pedido por el programa
usado = {}; I.acceso = lambda cual: os.path.join(T, f"acceso{cual}.lnk"); I.cerrar_programa = lambda espera=8: True; I.instalar = lambda p, v, **k: usado.update(k)
open(I.acceso(I.INICIO), "w").close(); llamadas.clear(); instalador.actualizar(False); assert usado == {"escritorio": False, "inicio": True} and llamadas[0][1:] == ("--minimizado", "--actualizado")
instalador.actualizar(True); assert llamadas[1][1:] == ("--actualizado",); ok("respeta los accesos directos y vuelve como estaba")
def rompe(*a, **k): raise OSError("simulado")
I.instalar = rompe; instalador.actualizar(False); assert llamadas[2][1:] == ("--minimizado",) and "no se pudo actualizar" in open(os.path.join(rutas.DATOS, "registro.txt"), encoding="utf8").read(); ok("si la instalación falla, reabre el programa que estaba")
print("TODO OK (%d)" % len(hecho)); sys.stdout.flush(); os._exit(0)
