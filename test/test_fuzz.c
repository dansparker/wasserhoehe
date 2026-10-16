/* Zufallstests: zig cc -fsanitize=undefined -I../firmware/src test_fuzz.c ../firmware/src/level.c */
#include <stdio.h>
#include <stdlib.h>
#include "level.h"

static uint32_t seed = 12345;
static uint32_t rnd(void) { seed = seed * 1103515245u + 12345u; return seed >> 8; }

int main(void)
{
    int fails = 0;
    const level_cfg_t cfg = { 3000, 250, 3200, 30, 5, 10 };

    for (int run = 0; run < 200000; run++) {
        uint16_t s[16];
        uint8_t n = (uint8_t)(rnd() % 17);
        uint16_t base = (uint16_t)(rnd() % 20000);
        for (int i = 0; i < n; i++) {
            switch (rnd() % 4) {
            case 0:  s[i] = (uint16_t)rnd(); break;                    /* Muell   */
            case 1:  s[i] = 0; break;                                  /* Timeout */
            default: s[i] = (uint16_t)(base + rnd() % 200);            /* Signal  */
            }
        }
        level_meas_t m = level_evaluate(&cfg, s, n);
        int8_t temp = (int8_t)(rnd() % 101 - 40);

        if (m.status > ST_UNSTABLE) { printf("status %u\n", m.status); fails++; }
        if (m.status == ST_OK) {
            if (m.valid < cfg.min_valid || m.valid > n)               { printf("valid\n"); fails++; }
            if (m.dist_mm < cfg.min_mm || m.dist_mm > cfg.max_mm)    { printf("dist %u\n", m.dist_mm); fails++; }
            if (m.level_mm > cfg.mount_mm)                           { printf("level\n"); fails++; }
            if (m.level_mm + m.dist_mm != cfg.mount_mm && m.level_mm != 0) { printf("sum\n"); fails++; }
        } else if (m.dist_mm || m.level_mm) { printf("err mit Wert\n"); fails++; }

        char buf[32];
        int len = level_format(buf, &m, temp);
        if (len <= 0 || len >= 32 || buf[len - 1] != '\n')           { printf("fmt\n"); fails++; }

        uint8_t sp[9];
        for (int i = 0; i < 9; i++) sp[i] = (uint8_t)rnd();
        if (rnd() & 1) sp[8] = ds18b20_crc8(sp, 8);
        int8_t t = 0;
        if (ds18b20_decode(sp, &t) && (t < -40 || t > 60))           { printf("temp %d\n", t); fails++; }
        if (fails > 10) break;
    }

    /* Temperatur-Extremwerte: Umrechnung monoton und ohne Ueberlauf */
    for (int t = -128; t <= 127; t++)
        if (echo_us_to_mm(65535, (int8_t)t) == 0 || echo_us_to_mm(1000000u, (int8_t)t) != echo_us_to_mm(65535, (int8_t)t))
            { printf("conv %d\n", t); fails++; }

    /* Report: 10 Tage Simulation, Pegel driftet langsam, gelegentlich Fehler */
    report_state_t rs = { 0 };
    uint32_t sent = 0, now = 0xFFF00000u;                /* Ueberlauf mittendrin */
    uint32_t last_sent = now, max_gap = 0;
    for (int i = 0; i < 86400; i++, now += 10000u) {
        level_meas_t m = { 1200, (uint16_t)(1800 + (i / 500) % 40), ST_OK, 9 };
        if (rnd() % 50 == 0) m = (level_meas_t){ 0, 0, ST_NO_ECHO, 0 };
        if (report_should_send(&rs, &m, now, 10, 300000u, 3)) {
            if (now - last_sent > max_gap && sent) max_gap = now - last_sent;
            last_sent = now; sent++;
        }
    }
    if (max_gap > 300000u + 2u * 10000u) {        /* Heartbeat + (FAIL_LIMIT-1) Perioden */ printf("Heartbeat-Luecke %u ms\n", max_gap); fails++; }
    printf("10 Tage: %u Meldungen (%.1f/h), groesste Luecke %u s\n", sent, sent / 240.0, max_gap / 1000);

    printf(fails ? "%d FEHLER\n" : "Fuzz OK\n", fails);
    return fails != 0;
}
