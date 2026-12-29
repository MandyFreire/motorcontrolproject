// Ciclos de CPU por cálculo no ATmega328P. Só a conta, sem leitura de sensor nem saída.
//   python ../gerar_c.py
//   avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -Os medir.c -o medir.elf -lm
//   simavr -m atmega328p -f 16000000 medir.elf
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/pgmspace.h>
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

static void medir(const char *nome, Escalonador esc) {
  Estado s = {0.1f, 0, 0, 0};
  uint32_t soma = 0;
  uint16_t maior = 0;
  for (int k = 0; k < 300; k++) {          // subida de 200 a 890 °C com ondulação
    float y = 200.0f + 2.3f * k + ((k % 7) - 3) * 0.5f;
    TCNT1 = 0;
    float u = pid(&s, esc, y + 60.0f - 0.2f * k, y);
    uint16_t c = TCNT1;
    sumidouro = u;
    soma += c;
    if (c > maior) maior = c;
  }
  printf("%s: ciclos med=%lu max=%u | us med=%lu max=%u\n", nome, soma / 300, maior, soma / 300 / 16, maior / 16);
}

int main(void) {
  UBRR0L = 103;
  UCSR0B = (1 << TXEN0);
  UCSR0C = (1 << UCSZ01) | (1 << UCSZ00);
  stdout = &saida;
  TCCR1A = 0; TCCR1B = (1 << CS10);
  medir("PID fixo", g_fixo);
  medir("PID por tabela", g_tabela);
  medir("Fuzzy no erro", g_fuzzy);
  medir("Fuzzy no erro e na temperatura", g_fuzzy_T);
  while (!(UCSR0A & (1 << TXC0))) { }
  cli();
  sleep_mode();
  for (;;) { }
}
