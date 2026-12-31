#!/usr/bin/env bash
# Compila el firmware sin tocar el teclado. Uso: compilar.sh [mapa de teclas ...]
# La primera vez baja SonixQMK en la versión exacta que se usó (unos cientos de MB).
BASE=62973ee48a976c6f7cc6d4f7b198bd48a2fdfe60
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
qmk="${QMK_K530:-$raiz/qmk_firmware}"
if [ ! -d "$qmk/.git" ]; then
  git init -q "$qmk" &&
  git -C "$qmk" config core.autocrlf false &&
  git -C "$qmk" remote add origin https://github.com/SonixQMK/qmk_firmware.git &&
  git -C "$qmk" fetch --depth 1 origin "$BASE" &&
  git -C "$qmk" checkout -q FETCH_HEAD &&
  git -C "$qmk" submodule update --init --depth 1 --jobs 6 || exit 1
fi
mkdir -p "$qmk/keyboards/redragon/k530"
cp -r "$raiz/firmware/k530/." "$qmk/keyboards/redragon/k530/" || exit 1
cd "$qmk" || exit 1
export SKIP_GIT=yes
[ $# -eq 0 ] && set -- luces
fallo=0
for km in "$@"; do  # de a uno: QMK usa un archivo de estado común
  make -j"$(nproc)" "redragon/k530:$km" > "/tmp/k530_$km.log" 2>&1
  rc=$?; echo "$km: código de salida $rc"
  if [ $rc -ne 0 ]; then fallo=1; grep -A12 -E "ERRORS|error:" "/tmp/k530_$km.log" | head -40; continue; fi
  sha256sum "redragon_k530_$km.bin"
done
sha256sum "$raiz/firmware/k530_luces.bin"
exit $fallo
