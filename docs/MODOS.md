# Crear modos

Un modo es un archivo `.py`. Los tuyos van en `%APPDATA%\Luces K530\modos`; el botón **+ Nuevo modo** crea uno con un ejemplo. Cada vez que guardás el archivo, el programa lo vuelve a cargar. Si tiene un error, lo muestra abajo de la ventana y las luces siguen andando.

> [!IMPORTANT]
> Un modo es un programa y puede hacer lo mismo que cualquier otro en tu PC. No uses modos de alguien en quien no confíes sin leerlos antes.

## Lo mínimo

```python
from utiles import *

NOMBRE = "Mi modo"
DESCRIPCION = "Qué se ve."

def cuadro(t, teclas, audio):
    return [hsv(k.x + t * 0.1) for k in teclas]
```

`cuadro` se llama unas 40 veces por segundo y devuelve **un color por tecla**: `(rojo, verde, azul)`, cada uno de 0 a 1.

| Dato | Qué es |
|---|---|
| `t` | segundos desde que se eligió el modo |
| `k.nombre` | `"A"`, `"Enter"`, `"Espacio"`… |
| `k.x`, `k.y` | centro de la tecla, de 0 a 1 |
| `k.fila` | de 0 (arriba) a 4 (abajo) |
| `k.rect` | `(x, y, ancho)` en teclas |
| `audio.bandas` | 14 valores de 0 a 1, de graves a agudos |
| `audio.graves`, `.medios`, `.agudos`, `.energia` | resúmenes, de 0 a 1 |
| `audio.izq`, `audio.der` | nivel de cada parlante |
| `audio.golpe` | salta a 1 con cada golpe de graves y baja solo |
| `audio.golpes` | cuántos golpes hubo, para detectar uno nuevo |
| `audio.fondo` | color del momento del tema |
| `audio.momento.nombre` | `"tranquilo"`, `"medio"` o `"intenso"` |

De `utiles` salen, entre otras: `hsv`, `mezclar`, `escalar`, `brillar` (superpone dos luces), `rampa` (degradés), `interpolar`, `limitar`, `vecinas`, `texto_fijo` y `dibujar_texto`. Están comentadas en [luces/utiles.py](../luces/utiles.py).

## Con memoria

Para recordar algo entre cuadros, escribí una clase `Modo`:

```python
from utiles import *

NOMBRE = "Semáforo de golpes"
DESCRIPCION = "Cambia de color con cada golpe."

class Modo:
    def __init__(self):
        self.vistos = 0
        self.tono = 0

    def cuadro(self, t, teclas, audio):
        if audio.golpes != self.vistos:
            self.vistos = audio.golpes
            self.tono += 0.15
        return [hsv(self.tono, 1, 0.3 + 0.7 * audio.golpe)] * len(teclas)
```

## Que reaccione al tocar

Heredá de `Tacto` y escribí `pintar`. `self.toques` son los toques recientes, con `.x`, `.fila`, `.t` (cuándo) y `.tono`:

```python
from utiles import *

NOMBRE = "Eco"
DESCRIPCION = "Cada tecla ilumina su columna."

class Modo(Tacto):
    DURA = 0.8

    def pintar(self, teclas):
        sal = []
        for k in teclas:
            c = NEGRO
            for q in self.toques:
                if abs(k.x * 15 - q.x) < 1:
                    c = brillar(c, hsv(q.tono, 1, 1 - (self.t - q.t) / self.DURA))
            sal.append(c)
        return sal
```

Con `SE_APAGA = "Escurrir"` (o cualquier efecto) el modo viene configurado para apagarse solo.

## Compartirlo

Si te gustó cómo quedó, mandá un *pull request*: los modos con música o únicos van en `luces/modos`, los que reaccionan en `luces/tacto` y los juegos en `luces/juegos`. Los que ya están son buenos ejemplos y la mayoría tiene menos de 40 líneas.
