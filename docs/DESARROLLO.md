# Desarrollo

## Correrlo desde el código

Con Python 3.13 en Windows:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\pip install -r requisitos.txt
.venv\Scripts\python luces\app.py
```

Después alcanza con abrir `Luces K530.cmd`. Si tenés instalada la versión normal, cerrala antes desde el ícono junto al reloj: solo puede haber una abierta.

## Cómo está armado

| Carpeta | Qué hay |
|---|---|
| `luces/` | el programa. `motor.py` arma los cuadros y se los manda al teclado; `app.py` es la ventana |
| `luces/modos`, `tacto`, `juegos` | un archivo por modo |
| `luces/audio.py` | bandas, golpes de graves (`Ataques`) y partes del tema (`Momento`) |
| `luces/apagados.py`, `sesion.py`, `actividad.py` | efectos de apagado y cuándo usarlos |
| `luces/actualizar.py`, `instalacion.py`, `instalador.py` | actualizaciones e instalador |
| `firmware/` | el firmware compilado y su código. Ver [FIRMWARE.md](FIRMWARE.md) |
| `herramientas/` | pruebas, armado, grabador e imágenes de la guía |

## Probar

```powershell
.venv\Scripts\python -X utf8 herramientas\probar.py
```

Corre todo a la vez en alrededor de un minuto. No necesita el teclado ni música: usa versiones simuladas.

## Armar el instalador

```powershell
.venv\Scripts\python -X utf8 herramientas\empaquetar.py
```

Deja `Instalar-Luces-K530.exe` y `Firmware-K530.zip` en `instalador\`.

## Publicar una versión

1. Agregá en `CAMBIOS.md` una sección con el número nuevo, por ejemplo `## 2.9`.
2. Corré `herramientas\publicar.py 2.9`.

Ese comando prueba todo, cambia el número de versión, muestra lo que va a subir y, cuando lo confirmás, lo manda con la etiqueta `v2.9`. GitHub arma el instalador y publica la versión, y los programas instalados se actualizan solos dentro de las 12 horas siguientes.
