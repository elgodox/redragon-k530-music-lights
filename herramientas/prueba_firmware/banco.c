#include <string.h>
#include "stub_qmk.h"
#include "raw_hid.h"
#define API __declspec(dllexport)
API uint32_t ahora; API uint8_t brillo = 255, salida[63][3], respuesta[32]; API int caps, reinicios;
led_config_t g_led_config = {.matrix_co = {[2] = {[0] = 28}}};
uint32_t timer_read32(void) { return ahora; }
uint32_t timer_elapsed32(uint32_t t) { return ahora - t; }
uint8_t rgb_matrix_get_val(void) { return brillo; }
void rgb_matrix_set_color(int i, uint8_t r, uint8_t g, uint8_t b) { salida[i][0] = r; salida[i][1] = g; salida[i][2] = b; }
led_t host_keyboard_led_state(void) { return (led_t){caps}; }
void reset_keyboard(void) { reinicios++; }
void raw_hid_send(uint8_t *d, uint8_t n) { memcpy(respuesta, d, n); }
bool rgb_matrix_indicators_advanced_user(uint8_t, uint8_t); void housekeeping_task_user(void); bool process_record_user(uint16_t, keyrecord_t *);
API void recibir(uint8_t *d) { uint8_t b[32]; memcpy(b, d, 32); raw_hid_receive(b, 32); }
API void dibujar(void) { memset(salida, 7, sizeof salida); for (int i = 0; i < 63; i += 9) rgb_matrix_indicators_advanced_user(i, i + 9 > 63 ? 63 : i + 9); }
API void tarea(void) { housekeeping_task_user(); }
API int tecla(int k, int p) { keyrecord_t r = {{p}}; return process_record_user(k, &r); }
API void hsv(uint8_t h, uint8_t s, uint8_t v, uint8_t *o) { RGB c = hsv_to_rgb((HSV){h, s, v}); o[0] = c.r; o[1] = c.g; o[2] = c.b; }
