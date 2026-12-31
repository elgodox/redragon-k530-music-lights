"""Corre todas las pruebas a la vez. No necesita el teclado."""
import os, subprocess, sys, time
aqui, t = os.path.dirname(os.path.abspath(__file__)), time.time()
procesos = {n: subprocess.Popen([sys.executable, "-X", "utf8", "-B", os.path.join(aqui, n + ".py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf8", errors="replace")
            for n in ("pruebas", "pruebas_modos", "pruebas_apagados", "pruebas_bloqueo", "pruebas_actualizar")}
mal = 0
for n, p in procesos.items():
    texto = p.communicate()[0]; bien = p.returncode == 0 and "TODO OK" in texto; mal += not bien
    print(f"{'ok   ' if bien else 'FALLA'} {n}"); bien or print(texto)
print(f"{time.time() - t:.0f} s"); sys.exit(bool(mal))
