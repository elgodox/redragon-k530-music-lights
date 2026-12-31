// SPDX-License-Identifier: GPL-2.0-or-later
//
// Mapa de teclas con luces controladas desde la PC (ecualizador y modos en vivo).
// Lo que manda la PC vive solo en RAM y se pinta encima del efecto elegido: si la PC
// deja de mandar, el teclado vuelve solo a su modo normal.

#include QMK_KEYBOARD_H
#include <string.h>
#include "raw_hid.h"
#include "eq.h"
#include "mapa_eq.h"

_Static_assert(EQ_LEDS == RGB_MATRIX_LED_COUNT, "mapa_eq.h no coincide con keyboard.json");

enum capas { _BASE, _FN };

enum teclas_propias {
    LUZ_PC = SAFE_RANGE, // acepta o ignora las luces que manda la PC
    FLASHEO,             // mantener 3 s para entrar en modo de flasheo
};

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [_BASE] = LAYOUT_60_ansi(
        KC_ESC,           KC_1,    KC_2,    KC_3,    KC_4,    KC_5,    KC_6,    KC_7,    KC_8,    KC_9,    KC_0,    KC_MINS, KC_EQL,  KC_BSPC,
        KC_TAB,           KC_Q,    KC_W,    KC_E,    KC_R,    KC_T,    KC_Y,    KC_U,    KC_I,    KC_O,    KC_P,    KC_LBRC, KC_RBRC, KC_BSLS,
        LT(_FN, KC_CAPS), KC_A,    KC_S,    KC_D,    KC_F,    KC_G,    KC_H,    KC_J,    KC_K,    KC_L,    KC_SCLN, KC_QUOT,          KC_ENT,
        KC_LSFT,                   KC_Z,    KC_X,    KC_C,    KC_V,    KC_B,    KC_N,    KC_M,    KC_COMM, KC_DOT,  KC_SLSH,          KC_RSFT,
        KC_LCTL,          KC_LGUI, KC_LALT,                            KC_SPC,                             KC_RALT, MO(_FN), KC_APP,  KC_RCTL
    ),
    [_FN] = LAYOUT_60_ansi(
        KC_GRV,           KC_F1,   KC_F2,   KC_F3,   KC_F4,   KC_F5,   KC_F6,   KC_F7,   KC_F8,   KC_F9,   KC_F10,  KC_F11,  KC_F12,  FLASHEO,
        _______,          RM_TOGG, KC_UP,   _______, RM_HUEU, RM_SPDD, RM_SPDU, _______, _______, _______, KC_PSCR, KC_HOME, KC_END,  _______,
        _______,          KC_LEFT, KC_DOWN, KC_RGHT, RM_SATU, _______, KC_MPRV, KC_MPLY, KC_MNXT, _______, KC_PGUP, KC_PGDN,          K530_BT_PAIR,
        _______,                   RM_PREV, RM_NEXT, LUZ_PC,  RM_VALD, RM_VALU, KC_VOLD, KC_VOLU, KC_MUTE, KC_INS,  KC_DEL,           _______,
        _______,          _______, _______,                            _______,                            _______, _______, _______, _______
    ),
};

// Bloq Mayús mantenido 2 s funciona como Fn, igual que en el firmware de fábrica.
uint16_t get_tapping_term(uint16_t keycode, keyrecord_t *record) {
    return keycode == LT(_FN, KC_CAPS) ? 2000 : TAPPING_TERM;
}

// ---------- Luces desde la PC ----------

enum comandos { CMD_INFO = 0xE0, CMD_EQ, CMD_PIXELES, CMD_ESTILO, CMD_SOLTAR };
enum fuentes { FUENTE_NINGUNA, FUENTE_EQ, FUENTE_PIXELES };

#define PROTOCOLO 1
#define PC_VENCE_MS 1000
#define FLASHEO_MS 3000

static bool        pc_permitida = true;
static uint8_t     pc_fuente    = FUENTE_NINGUNA;
static uint32_t    pc_ultimo;
static uint8_t     eq_nivel[EQ_BANDAS];
static uint8_t     eq_pico[EQ_BANDAS];
static eq_config_t eq_cfg = {.estilo = EQ_CLASICO, .saturacion = 255, .picos = 1, .fondo = 0};
static uint8_t     pixeles[RGB_MATRIX_LED_COUNT][3];

static bool     flasheo_apretado;
static uint32_t flasheo_desde;

static void pc_recibio(uint8_t fuente) {
    pc_fuente = fuente;
    pc_ultimo = timer_read32();
}

void raw_hid_receive(uint8_t *data, uint8_t length) {
    if (length < 32) {
        return;
    }
    switch (data[0]) {
        case CMD_INFO: {
            uint8_t r[32] = {CMD_INFO, PROTOCOLO, RGB_MATRIX_LED_COUNT, pc_permitida};
            raw_hid_send(r, sizeof(r));
            break;
        }
        case CMD_EQ:
            if (data[1] == EQ_BANDAS) {
                memcpy(eq_nivel, &data[2], EQ_BANDAS);
                memcpy(eq_pico, &data[2 + EQ_BANDAS], EQ_BANDAS);
                pc_recibio(FUENTE_EQ);
            }
            break;
        case CMD_PIXELES: {
            uint8_t desde = data[1], cantidad = data[2] & 0x7F;
            if (cantidad <= 9 && desde + cantidad <= RGB_MATRIX_LED_COUNT) {
                // Un solo buffer: el chip tiene 8 KB de RAM y no entra otro.
                memcpy(pixeles[desde], &data[3], cantidad * 3);
                if (data[2] & 0x80) { // último trozo del cuadro
                    pc_recibio(FUENTE_PIXELES);
                }
            }
            break;
        }
        case CMD_ESTILO:
            if (data[1] < EQ_ESTILOS) {
                eq_cfg = (eq_config_t){.estilo = data[1], .tono = data[2], .saturacion = data[3], .picos = data[4], .fondo = data[5]};
            }
            break;
        case CMD_SOLTAR:
            pc_fuente = FUENTE_NINGUNA;
            break;
    }
}

bool rgb_matrix_indicators_advanced_user(uint8_t led_min, uint8_t led_max) {
    if (pc_permitida && pc_fuente != FUENTE_NINGUNA) {
        uint8_t brillo = rgb_matrix_get_val();
        for (uint8_t i = led_min; i < led_max; i++) {
            if (mapa_eq[i][2] == 255) {
                continue;
            }
            if (pc_fuente == FUENTE_EQ) {
                eq_hsv_t c   = eq_tecla(eq_nivel, eq_pico, mapa_eq[i], &eq_cfg);
                RGB      rgb = hsv_to_rgb((HSV){c.h, c.s, ((uint16_t)c.v * brillo) / 255});
                rgb_matrix_set_color(i, rgb.r, rgb.g, rgb.b);
            } else {
                rgb_matrix_set_color(i, ((uint16_t)pixeles[i][0] * brillo) / 255, ((uint16_t)pixeles[i][1] * brillo) / 255, ((uint16_t)pixeles[i][2] * brillo) / 255);
            }
        }
    }
    if (host_keyboard_led_state().caps_lock) {
        uint8_t led = g_led_config.matrix_co[2][0];
        if (led >= led_min && led < led_max) {
            rgb_matrix_set_color(led, 160, 160, 160);
        }
    }
    return true;
}

void housekeeping_task_user(void) {
    if (pc_fuente != FUENTE_NINGUNA && timer_elapsed32(pc_ultimo) > PC_VENCE_MS) {
        pc_fuente = FUENTE_NINGUNA;
    }
    if (flasheo_apretado && timer_elapsed32(flasheo_desde) > FLASHEO_MS) {
        flasheo_apretado = false;
        reset_keyboard();
    }
}

bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    switch (keycode) {
        case LUZ_PC:
            if (record->event.pressed) {
                pc_permitida = !pc_permitida;
            }
            return false;
        case FLASHEO:
            flasheo_apretado = record->event.pressed;
            flasheo_desde    = timer_read32();
            return false;
        case RM_NEXT:
        case RM_PREV:
            // Elegir un modo del teclado le saca el control a la PC (Fn+C se lo devuelve).
            if (record->event.pressed && pc_fuente != FUENTE_NINGUNA) {
                pc_permitida = false;
            }
            return true;
    }
    return true;
}
