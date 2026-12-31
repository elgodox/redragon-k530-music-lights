<div align="center">

# Luces K530

**Tu música, tus teclas y tu PC en las luces del Redragon K530 Draconic.**

Firmware libre para el teclado y un programa para Windows con ecualizador en vivo, 41 modos, minijuegos y todo lo que se te ocurra programar.

[![Última versión](https://img.shields.io/github/v/release/elgodox/redragon-k530-music-lights?label=versi%C3%B3n&color=ff3b4e)](https://github.com/elgodox/redragon-k530-music-lights/releases/latest)
[![Descargas](https://img.shields.io/github/downloads/elgodox/redragon-k530-music-lights/total?label=descargas&color=1f232c)](https://github.com/elgodox/redragon-k530-music-lights/releases)
[![Licencia](https://img.shields.io/badge/licencia-GPL--2.0--or--later-1f232c)](LICENSE)

[**Descargar**](https://github.com/elgodox/redragon-k530-music-lights/releases/latest) · [Instalar](#instalación) · [Crear tus modos](docs/MODOS.md) · [Otros teclados](docs/OTROS_TECLADOS.md) · [English](README.en.md)

![Seis modos en acción](docs/img/modos.gif)

</div>

## Qué hace

- **Música en el teclado.** Escucha lo que suena en la PC (Spotify, YouTube, un juego) y lo dibuja en las teclas. Reconoce los golpes de graves y cambia el color de fondo según la parte del tema: tranquila, media o intensa.
- **Reacciona cuando escribís.** Doce modos donde cada tecla lanza ondas, pinta, salpica o deja estela.
- **Minijuegos.** Viborita, Pong, Simón, Buscaminas, uno de ritmo con *tu* música y más, jugados sobre las teclas.
- **Se apaga con estilo.** Si dejás de usarlo o bloqueás Windows, se apaga con uno de 12 efectos. Cada modo se configura aparte.
- **Modos propios.** Un archivo de Python de diez líneas ya es un modo, y se actualiza solo cada vez que lo guardás.
- **No molesta.** Vive como ícono junto al reloj, inicia con Windows y se actualiza solo.

| Grupo | Modos |
|---|---|
| **Música** (12) | Ecualizador, Pulso de graves, Fuego musical, Cascada, Espejo, Osciloscopio, Vúmetro estéreo, Vórtice, Tormenta, Fuegos artificiales, Pista de baile, Colonia viva |
| **Únicos** (9) | Aurora, Código, Lámpara de lava, Onda, Reloj, Cartel con tu mensaje, Estado de la PC, Espejo de pantalla, Pintado a mano |
| **Al tocar** (12) | Onda expansiva, Balde de pintura, Líneas de color, Corriente, Constelación, Estanque, Salpicadura, Estela, Mira láser, Mapa de calor, Negativo, Turbo |
| **Juegos** (8) | Viborita, Pong, Simón, Buscaminas, Cazatopos, Ritmo, Reflejos, Apagá las luces |

<div align="center">

![Modos que reaccionan al tocar](docs/img/al-tocar.gif)

*Modos que reaccionan al tocar*

![Los doce efectos de apagado](docs/img/apagados.gif)

*Los doce efectos de apagado*

<img src="docs/img/programa.png" width="560" alt="Ventana del programa">

</div>

## ¿Funciona con mi teclado?

Funciona con el **Redragon K530 Draconic RGB** que tiene el chip **SN32F248B** y aparece por USB como `0C45:5004`. Redragon vendió el K530 con chips distintos, así que conviene mirarlo antes. Con el teclado enchufado por cable, pegá esto en PowerShell:

```powershell
Get-PnpDevice -PresentOnly | Where-Object InstanceId -like 'USB\VID_0C45&PID_5004*'
```

Si aparece alguna línea, vas bien. De todos modos, el grabador confirma el chip antes de escribir y, si no es ese, no toca nada.

¿Tenés otro teclado con QMK? El programa no lo va a reconocer así como está, pero se puede adaptar: [cómo llevarlo a otro teclado](docs/OTROS_TECLADOS.md).

> [!NOTE]
> Se probó en un solo K530, que traía el firmware de fábrica 1.10. Si lo probás en otro, contá cómo te fue en [Issues](https://github.com/elgodox/redragon-k530-music-lights/issues).

## Instalación

Son dos pasos: primero el teclado (una sola vez) y después el programa (en cada PC donde lo uses).

### 1. Grabar el firmware en el teclado

> [!WARNING]
> Esto reemplaza el programa interno del teclado, y **el que trae ahora no se puede copiar antes**. Para volver atrás existe la versión de fábrica 1.06, que puede ser más vieja que la tuya. Lo hacés bajo tu responsabilidad, y es posible que pierdas la garantía.

1. Bajá **`Firmware-K530.zip`** de la [última versión](https://github.com/elgodox/redragon-k530-music-lights/releases/latest) y descomprimilo.
2. Conectá el teclado **por cable**, con el interruptor en modo USB.
3. Abrí **`Grabar firmware.cmd`** y escribí `GRABAR` cuando lo pida. Necesita internet la primera vez.
4. Esperá sin desenchufarlo: tarda menos de un minuto.

El detalle, los atajos nuevos y qué hacer si algo sale mal están en [docs/FIRMWARE.md](docs/FIRMWARE.md).

### 2. Instalar el programa

1. Bajá **`Instalar-Luces-K530.exe`** de la [última versión](https://github.com/elgodox/redragon-k530-music-lights/releases/latest). Necesita Windows 10 u 11 de 64 bits.
2. Abrilo y tocá **Instalar**. No pide permisos de administrador.

Windows puede avisar que «protegió tu PC», porque el programa no tiene una firma digital paga. Si lo bajaste de acá, tocá **Más información → Ejecutar de todas formas**. Si preferís no confiar, todo el código está en este repositorio y [lo podés armar vos](docs/DESARROLLO.md).

Sin el teclado conectado, el programa abre igual y muestra los modos en la vista previa.

## Uso

- Cerrar la ventana no apaga las luces: el programa sigue **junto al reloj**. Con clic derecho en el ícono cambiás de modo, lo pausás o salís.
- **Escuchar** elige qué salida de audio sigue.
- El botón **Al apagarse** define si ese modo se apaga solo, con qué efecto y a los cuántos segundos.
- **Pausar las luces** le devuelve el teclado a sus efectos propios, que también andan sin la PC.
- Las luces de la PC funcionan **por cable**. Por Bluetooth, el teclado usa sus efectos propios.

### Actualizaciones

El programa busca versiones nuevas en este repositorio al arrancar y cada 12 horas. Si hay una, la baja, comprueba que el archivo sea exactamente el publicado y la instala cuando la ventana está cerrada; las luces vuelven en unos segundos. Con la ventana abierta te muestra un botón. Se desactiva con la casilla **Actualizar solo**.

El firmware del teclado nunca se actualiza solo.

## Privacidad

- **Teclas:** los modos «Al tocar» necesitan saber qué tecla tocaste aunque estés en otra ventana. Escuchan solo el K530, solo mientras uno de esos modos está elegido, y usan la posición en el momento. No se guarda ni se manda nada: [podés leer el código](luces/pulsaciones.py).
- **Audio y pantalla:** se analizan en el momento y se descartan.
- **Internet:** la única conexión es la consulta de versiones a GitHub, y se puede desactivar.
- **Registro:** los avisos y errores quedan en tu PC, en `%APPDATA%\Luces K530\registro.txt`.

## Creá tu propio modo

En la pestaña **Mis modos** tocá **+ Nuevo modo**, o guardá un archivo como este en `%APPDATA%\Luces K530\modos`:

```python
from utiles import *

NOMBRE = "Latido"
DESCRIPCION = "Arcoíris que late con los graves."

def cuadro(t, teclas, audio):
    return [hsv(k.x + t * 0.1, 1, 0.3 + 0.7 * audio.golpe) for k in teclas]
```

La guía completa, con audio, teclas y juegos, está en [docs/MODOS.md](docs/MODOS.md).

## Preguntas frecuentes

**El programa dice «Solo vista previa».** No encuentra un K530 con este firmware conectado por cable. Revisá el cable, el interruptor USB/Bluetooth y que el firmware esté grabado.

**No reacciona a la música.** Fijate en **Escuchar** que esté elegida la salida por donde estás oyendo.

**¿Puedo volver al firmware de fábrica?** Sí, a la versión 1.06, con `Volver al firmware de fabrica.cmd`.

**¿Cómo lo desinstalo?** Desde Configuración → Aplicaciones, como cualquier programa. Tus modos y ajustes se conservan.

## Colaborar

Los modos nuevos, los arreglos y los informes de otros K530 son bienvenidos. Para empezar: [docs/DESARROLLO.md](docs/DESARROLLO.md).

## Créditos

- [QMK](https://github.com/qmk/qmk_firmware) y [SonixQMK](https://github.com/SonixQMK/qmk_firmware), la base del firmware.
- [uvera](https://github.com/uvera), que [llevó QMK al K530](https://github.com/SonixQMK/qmk_firmware/pull/489), incluido el Bluetooth. La carpeta [`firmware/k530`](firmware/k530) es su trabajo más el mapa de teclas `luces` de este proyecto.
- [SonixFlasherC](https://github.com/SonixQMK/SonixFlasherC), el programa que graba el teclado.
- [NumPy](https://numpy.org), [hidapi](https://github.com/trezor/cython-hidapi), [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch) y [PyInstaller](https://pyinstaller.org).
- Hecho con la ayuda de [Claude Code](https://claude.com/claude-code).

## Licencia

[GPL-2.0 o posterior](LICENSE), igual que QMK. Proyecto independiente, sin relación con Redragon.
