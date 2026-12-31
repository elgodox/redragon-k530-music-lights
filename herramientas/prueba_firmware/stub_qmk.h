// Reemplazo mínimo de QMK para correr keymap.c en la PC.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "color.h"
#define PROGMEM
#define MATRIX_ROWS 5
#define MATRIX_COLS 14
#define RGB_MATRIX_LED_COUNT 63
#define TAPPING_TERM 200
#define LAYOUT_60_ansi(...) {{0}}
#define LT(a, b) 1
#define SAFE_RANGE 100
enum { RM_NEXT = 3, RM_PREV = 4 };
typedef struct { struct { bool pressed; } event; } keyrecord_t;
typedef struct { bool caps_lock; } led_t;
typedef struct { uint8_t matrix_co[5][14]; } led_config_t;
extern led_config_t g_led_config;
uint32_t timer_read32(void);
uint32_t timer_elapsed32(uint32_t);
uint8_t  rgb_matrix_get_val(void);
void     rgb_matrix_set_color(int, uint8_t, uint8_t, uint8_t);
led_t    host_keyboard_led_state(void);
void     reset_keyboard(void);
