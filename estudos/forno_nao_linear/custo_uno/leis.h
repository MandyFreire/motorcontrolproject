// As quatro formas de escolher os ganhos e a lei PID, em C puro. Porte de ../controle.py;
// ../conferir.py compila este arquivo no PC e compara com o Python amostra a amostra.
#pragma once
#include <stdint.h>
#include "ganhos.h"

typedef struct { float I, d, y_ant; uint8_t iniciado; } Estado;
typedef struct { float Kp, Ki, Kd; } Ganhos;

static inline float prende(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }

static inline float interp3(const float *t, uint8_t i, float f) { return t[i] + f * (t[i + 1] - t[i]); }

static inline void posicao(float y, uint8_t *i, float *f) {
  float p = prende((y - T_INI) * (1.0f / T_PASSO), 0.0f, 2.0f);
  *i = p >= 1.0f ? 1 : 0;
  *f = p - *i;
}

static inline Ganhos g_fixo(float e, float de, float y) {
  (void)e; (void)de; (void)y;
  Ganhos g = {FIXO[0], FIXO[1], FIXO[2]};
  return g;
}

static inline Ganhos g_tabela(float e, float de, float y) {
  (void)e; (void)de;
  uint8_t i; float f;
  posicao(y, &i, &f);
  Ganhos g = {interp3(TAB[0], i, f), interp3(TAB[1], i, f), interp3(TAB[2], i, f)};
  return g;
}

static inline float superficie(const uint8_t t[7][7], uint8_t i, uint8_t j, float fi, float fj) {
  float a = pgm_read_byte(&t[i][j]), b = pgm_read_byte(&t[i + 1][j]);
  float c = pgm_read_byte(&t[i][j + 1]), d = pgm_read_byte(&t[i + 1][j + 1]);
  a += fi * (b - a);
  c += fi * (d - c);
  return a + fj * (c - a);
}

static inline Ganhos zhao(float ku, float tu, float se, float sde, float e, float de) {
  float pe = (prende(e / se, -1.0f, 1.0f) + 1.0f) * 3.0f;
  float pd = (prende(de / sde, -1.0f, 1.0f) + 1.0f) * 3.0f;
  uint8_t i = (uint8_t)pe, j = (uint8_t)pd;
  if (i > 5) i = 5;
  if (j > 5) j = 5;
  float fi = pe - i, fj = pd - j;
  Ganhos g;
  g.Kp = ku * (0.32f + 0.28f * superficie(R_KP, i, j, fi, fj));
  g.Kd = ku * tu * (0.08f + 0.07f * superficie(R_KD, i, j, fi, fj));
  g.Ki = g.Kp * g.Kp / (superficie(R_AL, i, j, fi, fj) * g.Kd);
  return g;
}

static inline Ganhos g_fuzzy(float e, float de, float y) {
  (void)y;
  return zhao(ZHAO[0], ZHAO[1], ZHAO[2], ZHAO[3], e, de);
}

static inline Ganhos g_fuzzy_T(float e, float de, float y) {
  uint8_t i; float f;
  posicao(y, &i, &f);
  return zhao(interp3(ZHAO_T[0], i, f), interp3(ZHAO_T[1], i, f), interp3(ZHAO_T[2], i, f),
              interp3(ZHAO_T[3], i, f), e, de);
}

typedef Ganhos (*Escalonador)(float e, float de, float y);

static inline float pid(Estado *s, Escalonador esc, float r, float y) {
  const float a = TF_S / (TF_S + TS_S);
  float e = r - y;
  if (!s->iniciado) { s->y_ant = y; s->iniciado = 1; }
  s->d = a * s->d + (1.0f - a) * (y - s->y_ant) * (1.0f / TS_S);
  s->y_ant = y;
  Ganhos g = esc(e, -s->d, y);
  float I_novo = s->I + g.Ki * e * TS_S;
  float bruto = g.Kp * e + I_novo - g.Kd * s->d;
  if (!((bruto > 1.0f && e > 0) || (bruto < 0 && e < 0))) s->I = I_novo;
  return prende(g.Kp * e + s->I - g.Kd * s->d, 0.0f, 1.0f);
}
