# El firmware del teclado

Es [SonixQMK](https://github.com/SonixQMK/qmk_firmware) con el [trabajo de uvera para el K530](https://github.com/SonixQMK/qmk_firmware/pull/489) y un mapa de teclas propio, `luces`, que recibe las luces por USB. Lo que manda la PC vive solo en la memoria RAM: si el programa se cierra, un segundo después el teclado vuelve a sus efectos.

## Grabarlo

> [!WARNING]
> El firmware que trae el teclado no se puede copiar antes de reemplazarlo. Para volver atrás existe la versión de fábrica 1.06. Lo hacés bajo tu responsabilidad.

Con el teclado por cable, abrí `Grabar firmware.cmd`. El grabador:

1. Baja [SonixFlasherC](https://github.com/SonixQMK/SonixFlasherC) de su sitio y comprueba su huella SHA-256.
2. Comprueba el firmware y te pide que escribas `GRABAR`.
3. Pasa el teclado a modo de grabación y **confirma que el chip sea de la familia SN32F240B con 64 KB**. Si no lo es, se detiene sin escribir.
4. Graba y espera a que el teclado vuelva a aparecer.

Para revisar todo sin mandarle nada al teclado:

```powershell
powershell -ExecutionPolicy Bypass -File herramientas\flashear.ps1 -Verificar
```

### Si algo sale mal

- **La grabación falló:** no desenchufes el teclado. Sigue en modo de grabación, así que podés abrir `Grabar firmware.cmd` otra vez.
- **El teclado no responde:** desenchufalo, mantené **Esc** apretado y enchufalo. Así entra en modo de grabación y podés volver a grabar.
- **«El chip no es el esperado»:** tu K530 es de otra versión y este firmware no le sirve. No se escribió nada: desenchufalo y volvé a enchufarlo.

### Volver al de fábrica

Abrí `Volver al firmware de fabrica.cmd`. Baja la versión 1.06 de la [base de datos de SonixQMK](https://github.com/SonixQMK/Mechanical-Keyboard-Database) y la graba con las mismas comprobaciones. Ese archivo es de Redragon y por eso no está en este repositorio.

## Atajos

**Fn** es la tecla de fábrica (a la derecha de AltGr) o **Bloq Mayús mantenido 2 segundos**.

| Fn + | Hace |
|---|---|
| Esc | la tecla que va a la izquierda del 1 |
| 1 … = | F1 … F12 |
| W A S D | flechas |
| P, [, ] | Impr Pant, Inicio, Fin |
| ;, ' | Re Pág, Av Pág |
| ., / | Insert, Supr |
| H, J, K | tema anterior, pausa, siguiente |
| N, M, coma | bajar volumen, subir volumen, silencio |
| Z, X | efecto propio anterior / siguiente |
| **C** | **aceptar o ignorar las luces de la PC** |
| V, B | menos / más brillo |
| T, Y | menos / más velocidad |
| R, F | cambiar color / saturación |
| Q | apagar o prender las luces |
| Enter | Bluetooth: tocar reconecta, 3 segundos empareja |
| **Borrar 3 s** | **modo de grabación** (deja de escribir hasta que lo desenchufes) |

## Compilarlo

Instalá [QMK MSYS](https://msys.qmk.fm) y abrí `herramientas\compilar.cmd`. La primera vez baja SonixQMK en la versión exacta que se usó (`62973ee48a`), le agrega la carpeta `firmware/k530` y compila. No toca el teclado. Al final muestra la huella del resultado y la del firmware publicado, para compararlas.

Si cambiás algo, copiá el resultado a `firmware/k530_luces.bin` y actualizá su huella en `herramientas/flashear.ps1`: el grabador rechaza cualquier archivo que no coincida.

## Protocolo

Paquetes Raw HID de 32 bytes (página `0xFF60`, uso `0x61`). El primero es el comando; todo vence después de un segundo sin novedades.

| Comando | Contenido | Qué hace |
|---|---|---|
| `0xE0` | — | Responde con el mismo comando y la versión del protocolo (1) |
| `0xE1` | cantidad, 14 bandas, 14 picos (0 a 255) | Ecualizador dibujado por el teclado |
| `0xE2` | primer LED, cantidad (hasta 9; el bit `0x80` marca el último), r g b por LED | Cuadro completo armado por la PC |
| `0xE3` | estilo, tono, saturación, picos, fondo | Aspecto del ecualizador |
| `0xE4` | — | La PC suelta el teclado ya mismo |

El cuadro se muestra recién cuando llega el paquete marcado como último, así nunca se ve a medio pintar.
