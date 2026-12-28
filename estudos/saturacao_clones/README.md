# Estudo: saturação e clones neurais do PID e do MPC

Por que redes treinadas com a mesma receita, e com erro de validação minúsculo, respondem de
forma diferente do controlador que copiam? Neste estudo a causa é o anti-windup: perto do
limite de tensão, um erro mínimo da rede muda a amostra em que o integrador congela.

O texto completo está em [`nota.md`](nota.md). **Tudo aqui é simulação**, com o modelo do
repositório. Nenhum arquivo fora desta pasta foi alterado, e os scripts só importam o `motorlib`.

## Rodar

As dependências são as do `requirements.txt` da raiz. Os scripts rodam de dentro desta pasta:

```bash
cd estudos/saturacao_clones
python conferir.py            # confere simulador e solvers, menos de 1 min
python resumo_mpc.py          # tabelas do MPC a partir dos CSVs, imediato
```

Os comandos abaixo refazem os resultados. Tempos aproximados em 4 núcleos.

| Comando | O que faz | Tempo |
|---|---|---|
| `python exp.py causa` | 100 redes e os testes causais | minutos |
| `python exp.py largura`, `ruido` ou `satprof` | sensibilidade a tamanho, ruído e referência | minutos |
| `python exp.py motores 0 20` e `20 40` | 40 motores, 40 redes em cada | minutos |
| `python sintonia.py 0 80` | PID de 80 motores (`ganhos_0_80.json`) | 10 min |
| `python solucao.py 0 20`, até `60 80` | compara as soluções para o PID | 3 min cada |
| `python ajuste.py` | sensibilidade à constante do back-calculation | minutos |
| `python clones_mpc.py 0 10` e `10 20` | clones do MPC com limite de tensão | 6 min cada |
| `python clones_rampa.py 0,1,2,3,4` | clones do MPC com limite de variação da tensão | 14 min |
| `python fig.py` e `python fig2.py` | figuras da nota | 1 min |

## Arquivos

- `lote.py`: simulador em lote, com as mesmas equações do `motorlib`.
- `mpc.py` e `mpc_rampa.py`: os dois MPC, resolvidos por ADMM.
- `resultados/`: um CSV por experimento, com uma linha por motor ou por rede.

## Como ler os números

- **Salto** é uma distância RMS até o professor acima de 0,1 % da referência.
- No MPC com limite de variação e integrador, o resíduo do ADMM chegou a 0,004 do limite de
  tensão (cerca de 0,05 V). Na versão com observador, ficou abaixo de 0,00001.
