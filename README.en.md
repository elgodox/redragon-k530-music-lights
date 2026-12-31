# Luces K530

**Your music, your keystrokes and your PC on the lights of the Redragon K530 Draconic.** Open firmware for the keyboard plus a Windows app with a live equalizer, 41 modes, mini-games and your own modes in Python. The app's interface is in Spanish. [Versión en español](README.md)

![Six modes](docs/img/modos.gif)

## Features

- **Music modes** that follow whatever your PC is playing, with bass-hit detection and a background that changes with the part of the song.
- **Reactive modes**: ripples, paint, splashes and trails from every key you press.
- **Mini-games** played on the keys: Snake, Pong, Simon, Minesweeper, a rhythm game that uses your own music.
- **Power-off effects**: 12 ways to go dark when you stop typing or lock Windows, set per mode.
- **Your own modes**: a ten-line Python file, reloaded every time you save it.
- **Automatic updates** from this repository. They can be turned off.

## Is my keyboard supported?

It supports the **Redragon K530 Draconic RGB with the SN32F248B chip**, USB ID `0C45:5004`. Redragon sold the K530 with different chips. The flashing script checks the chip before writing and stops if it is a different one. It has been tested on a single unit that shipped with factory firmware 1.10. For other QMK keyboards see [the porting notes](docs/OTROS_TECLADOS.md) (Spanish).

## Install

Get both files from the [latest release](https://github.com/elgodox/redragon-k530-music-lights/releases/latest).

> [!WARNING]
> Flashing replaces the keyboard's firmware, and **the one it has now cannot be backed up**. You can go back to factory version 1.06, which may be older than yours. Do it at your own risk; it may void your warranty.

1. **Keyboard, once.** Unzip `Firmware-K530.zip`, connect the keyboard by cable, run `Grabar firmware.cmd` and type `GRABAR` to confirm. Do not unplug it while it writes; it takes less than a minute.
2. **PC.** Run `Instalar-Luces-K530.exe` (Windows 10/11, 64-bit, no admin rights). Windows may show a SmartScreen warning because the app is not code-signed: choose *More info → Run anyway*, or [build it yourself](docs/DESARROLLO.md).

Lights sent by the PC work over the USB cable only. Over Bluetooth the keyboard uses its built-in effects.

## Privacy

Reactive modes read key positions from the K530 only, and only while one of them is selected. Nothing is stored or sent. Audio and screen colors are analyzed on the spot and discarded. The only network connection is the version check against GitHub.

## Credits and license

Built on [QMK](https://github.com/qmk/qmk_firmware), [SonixQMK](https://github.com/SonixQMK/qmk_firmware) and [uvera's K530 port](https://github.com/SonixQMK/qmk_firmware/pull/489). Flashing uses [SonixFlasherC](https://github.com/SonixQMK/SonixFlasherC). Licensed under [GPL-2.0-or-later](LICENSE). Not affiliated with Redragon.
