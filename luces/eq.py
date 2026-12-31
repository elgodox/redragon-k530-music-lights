"""El mismo cálculo que eq.h del firmware, para la vista previa. Si cambia uno, cambiar el otro (pruebas.py los compara)."""
TONO_CLASICO = (85, 64, 43, 21, 0)
CLASICO, ARCOIRIS, UN_COLOR = range(3)


def eq_tecla(nivel, pico, b0, b1, fila, estilo, tono, saturacion, picos, fondo):
    n, p = max(nivel[b0:b1 + 1]), max(pico[b0:b1 + 1])
    altura = 4 - fila
    v = min(255, max(0, n * 5 - altura * 255))
    s = saturacion if estilo == UN_COLOR else 255
    if estilo == ARCOIRIS:
        h = (tono + (b0 + b1) * 128 // 14) & 255
    elif estilo == UN_COLOR:
        h = tono
    else:
        h = TONO_CLASICO[altura]
    if picos and p > 25 and altura == (p * 5 - 1) // 255 and v < 200:
        v, s = 200, min(s, 110)
    return h, s, max(v, fondo)
