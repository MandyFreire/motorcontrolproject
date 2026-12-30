// Ciclos de CPU por cálculo no ATmega328P. Só a lei de controle, sem leitura de encoder nem PWM.
// Usa a mesma trajetória de arduino/benchmark/benchmark_ciclos.c.
//   avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -Os medir.c -o medir.elf -lm
//   simavr -m atmega328p -f 16000000 medir.elf
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <stdio.h>
#include "leis.h"

static int uart(char c, FILE *f) {
  (void)f;
  while (!(UCSR0A & (1 << UDRE0))) { }
  UDR0 = c;
  return 0;
}
static FILE saida = FDEV_SETUP_STREAM(uart, NULL, _FDEV_SETUP_WRITE);
static volatile float sumidouro;
#define REF (0.66666667f * WMAX)

static void medir(const char *nome, float (*lei)(Estado *, float, float)) {
  Estado s = {0, 0, 0, 0, 0, 0};
  uint32_t soma = 0;
  uint16_t maior = 0;
  for (int k = 0; k < 300; k++) {
    float y = REF * (1.0f - 1.0f / (1.0f + 0.03f * k)) + 0.02f * REF * ((k % 7) - 3);
    TCNT1 = 0;
    float u = lei(&s, REF, y);
    uint16_t c = TCNT1;
    sumidouro = u;
    soma += c;
    if (c > maior) maior = c;
  }
  printf("%s: ciclos med=%lu max=%u | us med=%lu max=%u\n", nome, soma / 300, maior, soma / 4800, maior / 16);
}

int main(void) {
  UBRR0L = 103;
  UCSR0B = (1 << TXEN0);
  UCSR0C = (1 << UCSZ01) | (1 << UCSZ00);
  stdout = &saida;
  TCCR1A = 0; TCCR1B = (1 << CS10);
  medir("PID completo", pid_inc);
  medir("Sugeno 2 entradas", sugeno2);
  medir("Sugeno 3 entradas", sugeno3);
  while (!(UCSR0A & (1 << TXC0))) { }
  cli();
  sleep_mode();
  for (;;) { }
}
