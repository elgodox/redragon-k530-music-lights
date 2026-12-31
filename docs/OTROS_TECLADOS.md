# Llevarlo a otro teclado

El programa está hecho para el K530, pero la idea sirve para cualquier teclado con **QMK**, luces **RGB Matrix** por tecla y conexión USB. Hace falta compilar firmware y tocar un poco de Python. Si tu teclado no tiene QMK, primero hay que conseguirlo: mirá la [lista de QMK](https://github.com/qmk/qmk_firmware/tree/master/keyboards) y la de [SonixQMK](https://github.com/SonixQMK/qmk_firmware/tree/sn32_develop/keyboards).

> [!WARNING]
> No grabes el firmware de este repositorio en otro teclado. Está compilado para las conexiones internas del K530.

## Firmware

1. Copiá `firmware/k530/keymaps/luces` a la carpeta `keymaps` de tu teclado.
2. En `keymap.c`, reemplazá `keymaps` por la distribución del tuyo. La parte que importa conservar es la de Raw HID y `rgb_matrix_indicators_advanced_user`.
3. Generá el mapa de luces con `herramientas/gen_teclas.py`, a partir del `keyboard.json` de tu teclado. Está escrito para 61 teclas en 5 filas: hay que ajustar los nombres, el nombre del `LAYOUT` y las cuentas que dependen de ese tamaño.
4. `RAW_IN_CAPACITY 1` está por los 8 KB de RAM del K530. Con más memoria se puede sacar.

## Programa

| Archivo | Qué cambiar |
|---|---|
| `luces/teclas.json` | reemplazarlo por el que generó `gen_teclas.py` |
| `luces/teclado.py` | `VID` y `PID` de tu teclado |
| `luces/motor.py` | `LEDS`, la cantidad de luces; y las cuentas con `k.x * 15` si no tiene 15 teclas de ancho |
| `luces/pulsaciones.py` | el `VID_0C45&PID_5004` y las teclas de más, para los modos «Al tocar» |
| `luces/app.py` | el tamaño del dibujo, si no son 15 × 5 teclas |

El [protocolo](FIRMWARE.md#protocolo) no depende del teclado. Si lo hacés andar en otro modelo, abrí un *issue*: puede servirle a mucha gente.
