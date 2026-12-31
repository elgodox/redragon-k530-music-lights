"""Publica una versión: publicar.py 2.9   (o --notas 2.9 para ver lo que se va a contar de ella)"""
import os, re, subprocess, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(RAIZ)


def notas(version):
    m = re.search(rf"^## {re.escape(version)}\n(.*?)(?=^## |\Z)", open("CAMBIOS.md", encoding="utf8").read(), re.S | re.M)
    if not m or not m[1].strip():
        sys.exit(f"Falta contar los cambios: agregá una sección «## {version}» en CAMBIOS.md")
    return m[1].strip()


def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True, encoding="utf8").stdout.strip()


def principal():
    sys.stdout.reconfigure(encoding="utf8")
    if sys.argv[1:2] == ["--notas"]:
        return print(notas(sys.argv[2]))
    if len(sys.argv) != 2 or not re.fullmatch(r"\d+(\.\d+){1,2}", sys.argv[1]):
        sys.exit(__doc__)
    version, archivo = sys.argv[1], "luces/rutas.py"
    notas(version)
    codigo = open(archivo, encoding="utf8").read()
    actual = re.search(r'^VERSION = "([\d.]+)"', codigo, re.M)[1]
    if [int(x) for x in version.split(".")] < [int(x) for x in actual.split(".")]:
        sys.exit(f"La versión actual es la {actual}: la nueva tiene que ser mayor")
    if git("branch", "--show-current") != "main" or git("tag", "--list", "v" + version):
        sys.exit("Hay que estar en main y con una versión que no se haya publicado")

    def escribir(texto):
        with open(archivo, "w", encoding="utf8", newline="\n") as f:
            f.write(texto)

    escribir(codigo.replace(f'VERSION = "{actual}"', f'VERSION = "{version}"', 1))
    if subprocess.run([sys.executable, "-X", "utf8", "herramientas/probar.py"]).returncode:
        escribir(codigo)
        sys.exit("Hay pruebas que fallan: no se publicó nada")
    print(f"\nSe va a publicar la {version} con estos archivos:\n{git('status', '--short') or '(sin cambios)'}\n\n{notas(version)}\n")
    if input("¿Publicar? Los programas instalados se van a actualizar solos (s/n): ").strip().lower() != "s":
        escribir(codigo)
        sys.exit("No se publicó nada")
    git("add", "-A")
    if git("status", "--porcelain"):
        git("commit", "-m", f"Versión {version}")
    git("tag", "-a", "v" + version, "-m", f"Versión {version}")
    git("push", "--atomic", "origin", "main", "v" + version)
    print("Listo. GitHub la arma y la publica en unos minutos.")


if __name__ == "__main__":
    principal()
