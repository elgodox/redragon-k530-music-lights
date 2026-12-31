// Modos propios que quedan grabados en el teclado y andan sin la PC.
// Para agregar otro: sumar su RGB_MATRIX_EFFECT(NOMBRE) y su función, compilar y flashear.
RGB_MATRIX_EFFECT(FUEGO)

#ifdef RGB_MATRIX_CUSTOM_EFFECT_IMPLS

// Llamas desde la fila de abajo. Usa el tono y el brillo elegidos en el teclado.
static bool FUEGO(effect_params_t *params) {
    RGB_MATRIX_USE_LIMITS(led_min, led_max);
    uint16_t t = scale16by8(g_rgb_timer, qadd8(rgb_matrix_config.speed / 4, 8));
    for (uint8_t i = led_min; i < led_max; i++) {
        RGB_MATRIX_TEST_LED_FLAGS();
        uint8_t x      = g_led_config.point[i].x;
        uint8_t altura = 64 - g_led_config.point[i].y;
        uint8_t llama  = sin8(x * 3 + t) / 3 + sin8(x * 5 - t * 2) / 3 + sin8(altura * 4 + t * 3) / 3;
        uint8_t calor  = qsub8(qadd8(llama, 90), altura * 3);
        HSV     hsv    = {rgb_matrix_config.hsv.h + calor / 8, 255 - (calor > 220 ? (calor - 220) * 3 : 0), scale8(calor, rgb_matrix_config.hsv.v)};
        RGB     rgb    = rgb_matrix_hsv_to_rgb(hsv);
        rgb_matrix_set_color(i, rgb.r, rgb.g, rgb.b);
    }
    return rgb_matrix_check_finished_leds(led_max);
}

#endif // RGB_MATRIX_CUSTOM_EFFECT_IMPLS
