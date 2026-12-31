// Cálculo del ecualizador, sin dependencias de QMK para poder probarlo en la PC.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define EQ_BANDAS 14
#define EQ_FILAS 5

enum { EQ_CLASICO, EQ_ARCOIRIS, EQ_UN_COLOR, EQ_ESTILOS };

typedef struct {
    uint8_t estilo;
    uint8_t tono;
    uint8_t saturacion;
    uint8_t picos;
    uint8_t fondo;
} eq_config_t;

typedef struct {
    uint8_t h, s, v;
} eq_hsv_t;

static inline eq_hsv_t eq_tecla(const uint8_t *nivel, const uint8_t *pico, const uint8_t mapa[3], const eq_config_t *cfg) {
    static const uint8_t tono_clasico[EQ_FILAS] = {85, 64, 43, 21, 0}; // de abajo hacia arriba: verde a rojo

    uint8_t n = 0, p = 0;
    for (uint8_t b = mapa[0]; b <= mapa[1]; b++) {
        if (nivel[b] > n) n = nivel[b];
        if (pico[b] > p) p = pico[b];
    }
    uint8_t  altura = EQ_FILAS - 1 - mapa[2];
    uint16_t escala = (uint16_t)n * EQ_FILAS;
    uint16_t umbral = (uint16_t)altura * 255;
    uint16_t lleno  = escala > umbral ? escala - umbral : 0;
    eq_hsv_t c;
    c.v = lleno > 255 ? 255 : lleno;
    c.s = cfg->estilo == EQ_UN_COLOR ? cfg->saturacion : 255;
    switch (cfg->estilo) {
        case EQ_ARCOIRIS:
            c.h = cfg->tono + (uint8_t)(((uint16_t)(mapa[0] + mapa[1]) * 128) / EQ_BANDAS);
            break;
        case EQ_UN_COLOR:
            c.h = cfg->tono;
            break;
        default:
            c.h = tono_clasico[altura];
            break;
    }
    // Marca de pico: queda un instante en la fila más alta que tocó la barra.
    if (cfg->picos && p > 25 && altura == ((uint16_t)p * EQ_FILAS - 1) / 255 && c.v < 200) {
        c.v = 200;
        c.s = c.s > 110 ? 110 : c.s;
    }
    if (c.v < cfg->fondo) c.v = cfg->fondo;
    return c;
}
