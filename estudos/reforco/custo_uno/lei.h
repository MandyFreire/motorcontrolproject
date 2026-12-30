// Rede 4-8-1 com o filtro, a derivada e o anti-windup do estudo. Forma de posição.
#pragma once
#ifdef __AVR__
#include <avr/pgmspace.h>
#define LE(x) pgm_read_float(&(x))
#else
#define PROGMEM
#define LE(x) (x)
#endif
#include "pesos.h"

typedef struct { float integ, yf, df; unsigned char ligado; } Estado;

static float rede(const float *x) {
  float v = B2;
  for (unsigned char h = 0; h < 8; h++) {
    float s = LE(B1[h]);
    for (unsigned char j = 0; j < 4; j++) s += LE(W1[h][j]) * x[j];
    if (s > 0.0f) v += LE(W2[h]) * s;
  }
  return v;
}

static float passo(Estado *s, float r, float y) {
  if (!s->ligado) { s->yf = y; s->ligado = 1; }
  float yf = AM * s->yf + (1.0f - AM) * y;
  s->df = ALFA_D * s->df + (1.0f - ALFA_D) * (yf - s->yf) * INV_TS;
  s->yf = yf;
  float e = r - yf;
  float x[4] = {r, yf, s->integ + e * TS, s->df};
  float v = rede(x);
  if ((v > VMAX && e > 0.0f) || (v < -VMAX && e < 0.0f)) {
    x[2] = s->integ;                    // integrador congelado, a rede roda outra vez
    v = rede(x);
  }
  s->integ = x[2];
  return v > VMAX ? VMAX : v < -VMAX ? -VMAX : v;
}
