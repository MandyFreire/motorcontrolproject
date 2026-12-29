# Custo de cálculo contra IAE, ITAE e ISE

Comparação sugerida pelo Marco Antônio nos comentários do post. Usa os ganhos e pesos de `results/ctms`, sem sintonia nova. É simulação, no modelo didático do motor.

| Ensaio | Índice | PID | Fuzzy PI | Rede neural |
|---|---|---|---|---|
| | **Custo por cálculo** | 0,24 ms | 0,37 ms | 1,10 ms |
| Degrau de referência | IAE (rad) | 0,293 | 0,377 | 0,293 |
| | ITAE (rad·s) | 0,0759 | 0,1085 | 0,0759 |
| | ISE (rad²/s) | 0,151 | 0,223 | 0,151 |
| Degrau de carga | IAE (rad) | 0,0220 | 0,0143 | 0,0220 |
| | ITAE (rad·s) | 0,00796 | 0,00465 | 0,00796 |
| | ISE (rad²/s) | 0,000669 | 0,000356 | 0,000669 |

- **Ao seguir a referência**, o PID ganha nos três índices e custa menos.
- **Quando entra carga**, o Fuzzy ganha nos três, com erro de 35 % a 47 % menor, e custa 54 % a mais.
- **A rede** empata com o PID e custa 4,5 vezes o tempo dele.

## Como foi calculado

O erro é e = r − ω, com Ts = 10 ms. As integrais viram somas, com a mesma regra do `motorlib`:

```
IAE = Σ|e_k|·Ts        ITAE = Σ t_k·|e_k|·Ts        ISE = Σ e_k²·Ts
```

- **Referência:** degrau de 0,799 rad/s, de 0 a 6 s.
- **Carga:** 5 % do torque de partida em t = 3 s. A soma começa nesse instante, e o relógio do ITAE também zera ali.

Os três índices contam histórias diferentes. O ISE pesa os erros grandes do começo e o ITAE pesa os erros que demoram a sumir. Graham e Lathrop comparam os três em [*Synthesis of "optimum" transient response*](https://apps.dtic.mil/sti/tr/pdf/AD0021966.pdf) (WADC TR 53-66, 1953).

O custo é a média de ciclos por cálculo do ATmega328P, dividida por 16.000: 3.882, 5.984 e 17.607 ciclos. Foi medido no simulador simavr, só a lei de controle, sem leitura de encoder nem PWM.

## Auditar

1. `python estudos/custo_x_erro/custo_x_erro.py`, na raiz do projeto. Ele grava `tabela.csv` e para com erro se o IAE ou o ITAE não baterem com `results/ctms/metricas.json`.
2. Para o custo, com avr-gcc e simavr instalados, dentro de `arduino/benchmark`:

```bash
avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -Os -I../motor_control benchmark_ciclos.c -o bench.elf -Wl,-u,vfprintf -lprintf_flt -lm
simavr -m atmega328p -f 16000000 bench.elf
```

Medido com avr-gcc 7.3.0. Outra versão do compilador muda um pouco os ciclos. O script guarda os ciclos medidos como constantes, então refaça esta etapa se mudar o firmware.
