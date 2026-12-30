// Leis incrementais do estudo, em float, com os ganhos de ganhos.h (gerado por gerar_c.py).
#pragma once
#include <math.h>
#ifdef __AVR__
#include <avr/pgmspace.h>
#define LER(p) pgm_read_float(p)
#else
#define PROGMEM
#define LER(p) (*(p))
#endif
#include "ganhos.h"

typedef struct { float u, yf, y1, r1, df; unsigned char ini; } Estado;
typedef struct { float e, d, a; } Entradas;

static inline float sat(float x, float m) { return x > m ? m : x < -m ? -m : x; }

static inline Entradas entradas(Estado *s, float r, float y, float b, float am) {
  if (!s->ini) { s->yf = s->y1 = y; s->ini = 1; }
  s->yf = am * s->yf + (1.0f - am) * y;
  float dy = s->yf - s->y1;
  float df = ALFA_D * s->df + (1.0f - ALFA_D) * INV_TS * dy;
  Entradas x = {r - s->yf, b * (r - s->r1) - dy, s->df - df};
  s->y1 = s->yf; s->df = df; s->r1 = r;
  return x;
}

static float pid_inc(Estado *s, float r, float y) {
  Entradas x = entradas(s, r, y, PID_B, PID_AM);
  s->u = sat(s->u + PID_KITS * x.e + PID_KP * x.d + PID_KD * x.a, VMAX);
  return s->u;
}

// célula e peso de x em [-WMAX, -p, 0, p, WMAX]
static inline unsigned char celula(float x, float p, float inv_p, float inv_f, float *t) {
  unsigned char neg = x < 0.0f;
  float m = neg ? -x : x, q;
  unsigned char fora = m > p;
  if (m > WMAX) m = WMAX;
  q = fora ? (m - p) * inv_f : m * inv_p;
  *t = neg ? 1.0f - q : q;
  return fora ? (neg ? 0 : 3) : (neg ? 1 : 2);
}

static inline float bilinear(const float *c, float te, float td) {
  float v0 = LER(c), v1 = LER(c + 1), v5 = LER(c + 5), v6 = LER(c + 6);
  v0 += td * (v1 - v0);
  v5 += td * (v6 - v5);
  return v0 + te * (v5 - v0);
}

static float sugeno2(Estado *s, float r, float y) {
  Entradas x = entradas(s, r, y, S2_B, S2_AM);
  float te, td;
  unsigned char i = celula(x.e, S2_PE, S2_IPE, S2_IFE, &te);
  unsigned char j = celula(x.d, S2_PD, S2_IPD, S2_IFD, &td);
  s->u = sat(s->u + bilinear(&S2_C[i][j], te, td), VMAX);
  return s->u;
}

static float sugeno3(Estado *s, float r, float y) {
  Entradas x = entradas(s, r, y, S3_B, S3_AM);
  float te, td, ta = sat(x.a, AMAX) * INV_AMAX;
  unsigned char i = celula(x.e, S3_PE, S3_IPE, S3_IFE, &te);
  unsigned char j = celula(x.d, S3_PD, S3_IPD, S3_IFD, &td);
  float f0 = bilinear(&S3_C[1][i][j], te, td);
  float f1 = bilinear(&S3_C[ta >= 0.0f ? 2 : 0][i][j], te, td);
  if (ta < 0.0f) ta = -ta;
  s->u = sat(s->u + f0 + ta * (f1 - f0), VMAX);
  return s->u;
}
