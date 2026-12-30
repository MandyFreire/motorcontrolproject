# Treino por reforço a partir da rede que copia o PID

**Tudo aqui é simulação**, no motor didático do repositório. Nada foi medido em bancada.

## 1. Pergunta e resposta

A rede publicada neste repositório aprendeu copiando o PID, então o teto dela era o próprio PID. A sugestão do Alexandre foi continuar o treino por reforço a partir dessa cópia. A rede passa do professor? E passa de um PID bem ajustado?

**Resposta.** Passa com folga do PID que ela copiou. Contra um PID ajustado com os mesmos recursos e os mesmos limites, a vantagem fica entre 2 % e 5 %.

Erro acumulado (IAE) em 1.000 motores sorteados que não entraram em nenhum treino, com a rede da 3ª rodada, a final:

| Rede treinada por reforço contra | Diferença no erro | Ganha em |
|---|---|---|
| a rede publicada, que copia o PID | −20,1 % | 999 de 1.000 |
| o PID completo de mesmas entradas, que ela copiou para começar | −5,2 % | 928 de 1.000 |
| **o melhor PID completo que consegui, na forma incremental** | **−2,0 %** | **710 de 1.000** |
| o fuzzy do estudo anterior, reajustado | +1,5 % | 366 de 1.000 |

- **Começar do clone vale pela segurança do treino.** As três sementes ficaram entre 5 % e 6 % melhores que o PID. Do zero, uma ficou 8 % melhor, uma empatou e uma ficou 19 % pior.
- **O reforço explora qualquer brecha da régua.** Aconteceu duas vezes neste estudo e está contado na seção 5.
- **Custa mais.** A rede tem 49 números e leva 1,28 ms no Arduino Uno. O PID completo incremental tem 5 e leva 0,26 ms.

![Aprendizado](aprendizado.png)

## 2. Por que copiar tem teto e reforço não

**Copiar.** A clonagem escolhe os pesos θ que minimizam a distância entre a saída da rede e a do PID, `mín Σ (rede(x) − PID(x))²`. O menor valor possível é zero, e nele a rede é o PID. O desempenho no motor nem aparece na conta.

**Reforço.** O objetivo passa a ser o resultado no motor:

```
máx  E[ R ],   R = −custo do ensaio
```

A esperança é sobre motores, referências, cargas e ruídos sorteados. O PID deixa de ser o alvo e vira só o ponto de partida.

**A rede contém o PID.** Com ReLU(z) = máx(0, z), dois neurônios bastam para passar um valor sem deformar:

```
ReLU(z) − ReLU(−z) = z        z = 0,7: 0,7 − 0 = 0,7        z = −0,7: 0 − 0,7 = −0,7
```

Basta z = Kp·(b·r − yf) + Ki·∫e − Kd·df para a rede ser exatamente o PID completo. Logo, **nos ensaios do treino, a melhor rede nunca é pior que o melhor PID**. Isso não garante que o treino a encontre, nem que ela ganhe em ensaios novos.

É a mesma lógica do fuzzy no [estudo anterior](../fuzzy_projetado/nota.md#32-o-pid-está-dentro-do-fuzzy). Lawrence e colegas [1] seguem o caminho inverso e tratam o próprio PID como uma rede rasa, treinada por reforço num equipamento real.

## 3. O algoritmo

### 3.1 Por que explorar nos parâmetros

Reforço precisa experimentar. O caminho mais conhecido é somar ruído à ação. Aqui a ação é a tensão, e este estudo limita o quanto a tensão pode oscilar, então o ruído de exploração estragaria a própria medida.

O PGPE (*parameter-exploring policy gradients*) sorteia os **parâmetros** e deixa a lei fixa durante o ensaio [2]. As ações são determinísticas dentro de cada ensaio, o que reduz a variância do gradiente estimado. Recht [3] mostra que busca aleatória nos parâmetros é um rival simples e forte em problemas de controle, e Mania e colegas [5] relatam o mesmo em locomoção simulada.

### 3.2 As equações

Para cada direção ε sorteada de uma normal, testam-se dois controladores, θ + σε e θ − σε, **nos mesmos motores**:

```
gradiente ≈ média de  ε·(R⁺ − R⁻) / (2σ)
```

É a amostragem simétrica de [2, eq. 8], parecida com uma diferença central. O modelo do motor não entra no gradiente, só o resultado dos ensaios.

**Conta à mão.** Custo θ², com θ = 1, σ = 0,1 e um sorteio ε = 0,5:

```
R⁺ = −(1,05)² = −1,1025        R⁻ = −(0,95)² = −0,9025
gradiente = 0,5·(−1,1025 + 0,9025) / 0,2 = −0,5
```

O valor exato é −2θ = −2. Um sorteio só dá −2·ε², e a média de ε² é 1, então a média de muitos sorteios chega a −2. Por isso o método gasta tantos ensaios. O item 6 do `conferir.py` repete essa conta com 200.000 direções e três parâmetros.

### 3.3 O que foi usado

| Item | Valor |
|---|---|
| iterações | 600 |
| direções por iteração | 32, ou 64 controladores |
| motores por iteração | 32 novos, com J, b, K, R e L em ±25 % |
| exploração σ | 5 % do tamanho médio dos pesos de cada camada, caindo a 0,5 % |
| passo (Adam) | 2 % desse tamanho, caindo a 0,2 % |
| recompensa | trocada pelo posto entre os 64, para uma queda grande não dominar |
| escolha final | a cada 10 iterações, nota em 48 ensaios fixos. Fica a melhor |

Tempo de motor simulado por treino:

```
1ª rodada   601·64·32 ensaios·6 s              =  7.385.088 s =  85 dias
2ª e 3ª     601·64·(32·6 s + 16·10 s)          = 13.539.328 s = 157 dias
```

Isso só é viável em simulação. Lawrence e colegas [1] treinaram um PID num equipamento real em 30 a 50 minutos, com apenas os ganhos para ajustar.

## 4. As redes e a régua

| Rede | Entradas | Parâmetros | Professor |
|---|---|---|---|
| de 3 entradas | e, ∫e, d, as da rede publicada | 41 | PID publicado |
| completa | r, yf, ∫e, df, as do PID completo | 49 | PID completo |

yf é a medição filtrada com constante de 0,10 s. As duas usam o mesmo anti-windup do `motorlib`.

**A régua é a do estudo do fuzzy:** média do erro na partida e do erro com carga, relativos ao PID publicado, com sobressinal até 5 % na partida, atividade da tensão até a do PID publicado e pico de sensibilidade Ms até 1,6. Os itens 4, 8 e 9 do `conferir.py` mostram que as políticas ajustadas cumprem os limites nos ensaios de escolha.

**O algoritmo funciona?** Ajustei o PID pelos dois métodos. O reforço chegou a 0,8 % do ótimo do otimizador no PID de 3 ganhos (1,130 contra 1,121) e a 0,8 % no completo (0,752 contra 0,746). As sementes piores ficaram a 1,3 %.

## 5. Três rodadas e duas brechas

Rede completa a partir do clone, contra o PID completo de mesmas entradas. A última coluna é o quanto a velocidade passa do alvo nas descidas, no pior dos 1.000 motores.

| Rodada | O que mudou | Nos ensaios de escolha | Em 1.000 motores novos | Passa do alvo |
|---|---|---|---|---|
| 1ª | treino só com partida do zero e carga | −7,5 % | **+10,1 %** | não medido |
| 2ª | entram subidas e descidas de velocidade | −8,3 % | −11,8 % | **12,6 %** da máxima |
| 3ª | a rede não pode passar do alvo mais que o PID | −5,0 % | −5,2 % | 3,8 % |

O PID completo passa do alvo em até 4,4 %.

**Brecha 1, o que o treino não mostra.** Na 1ª rodada o motor sempre partia parado. A rede ganhou nos ensaios de escolha, e também em 904 de 1.000 motores novos com a mesma manobra. Quando a velocidade precisou descer, errou 64 % mais que o PID incremental nesse trecho.

**Brecha 2, o que a régua não cobra.** Na 2ª rodada a vantagem de 11,8 % parecia definitiva. Só que o limite de sobressinal valia na partida, e a rede aprendeu a frear forte demais nas descidas. Com a mesma exigência feita ao PID, a vantagem caiu para menos da metade.

O limite da 3ª rodada é 2,02 % da velocidade máxima nos 48 ensaios de escolha. O PID completo passa 2,013 %, então ele já cumpria o limite e não precisou ser reajustado.

A 2ª e a 3ª rodada nasceram depois de eu ver os testes da anterior. Por isso cada uma foi avaliada em motores com semente nova, e a tabela da seção 1 usa a última, que não influenciou nenhuma escolha.

## 6. Resultados

![Respostas](respostas.png)

### 6.1 Clone ou zero

Razão de erro contra o PID de mesmas entradas, nos 1.000 motores. Abaixo de 1 a rede ganha.

| Rede | A partir do clone, por semente | Do zero, por semente |
|---|---|---|
| 3 entradas, 2ª rodada | 0,772 · 0,777 · 0,778 | 0,767 · 0,760 · 0,745 |
| completa, 3ª rodada | 0,944 · 0,948 · 0,936 | 1,192 · 0,999 · 0,923 |

- **O clone acelera.** Na rede de 3 entradas, igualar o PID levou 10 iterações, contra 130 a 210 do zero. Na completa levou 60 a 160, e do zero só uma das três sementes conseguiu, em 410.
- **O clone não leva mais longe.** As melhores redes do zero erram menos que as escolhidas a partir do clone, com diferença de 2,7 % na completa e 3,6 % na de 3 entradas. Uma explicação possível é que o clone prende a busca perto do professor. Não testei isso.
- A semente apresentada é sempre a de menor custo nos ensaios de escolha, sem olhar o teste.

### 6.2 A rede de 3 entradas

Na 2ª rodada ela erra 22,8 % menos que o PID de 3 ganhos ajustado e 13,2 % menos que a rede publicada. Ainda perde por 3,0 % para o PID completo. **Dar ao PID a entrada certa valeu mais que trocar o PID por uma rede.** Ela também passa muito do alvo nas descidas, até 19,6 %, porque não teve 3ª rodada.

### 6.3 O que a rede final aprendeu

Ganhos locais em regime, iguais a 30, 67 e 90 % da velocidade:

| | na referência | Kp | Ki | Kd |
|---|---|---|---|---|
| rede final | 23,3 | 36,7 | 65 | 4,0 |
| PID completo | 18,2 | 39,3 | 84,7 | 4,1 |

**Perto do alvo a rede final é um PID linear.** A diferença só aparece longe dele, quando algum neurônio liga ou desliga. O ganho maior foi na partida, 7 % sobre o PID de mesmas entradas.

### 6.4 Outras situações

J no motor nominal. O PID publicado vale 1.

| Situação | PID completo | PID incremental | Rede final |
|---|---|---|---|
| ruído novo | 0,766 | 0,781 | 0,745 |
| sem ruído | 0,717 | 0,708 | 0,696 |
| ruído 4 vezes maior | 0,864 | 1,252 | 0,838 |
| medição quantizada em 2 % e atraso de 1 amostra | 0,785 | 0,807 | 0,762 |

### 6.5 Fora do que o treino mostrou

Erro parado no último segundo, em % da referência:

| | giro ao contrário | carga de 16 % (treino até 8 %) |
|---|---|---|
| PID publicado | 0,1 % | 0,2 % |
| PID completo | 0,2 % | 0,3 % |
| **rede publicada** | **59,2 %** | 0,2 % |
| rede de 3 entradas, clone + reforço, 2ª rodada | 19,6 % | 0,3 % |
| rede final | 0,7 % | 0,3 % |

**A rede publicada não funciona com o motor girando ao contrário.** Conferi com o próprio `MLPController` do `motorlib`. Com alvo de −60 %, ela para em −23 % com −2,75 V, e o PID chega a −60 %. No treino ela só viu alvos positivos, e uma rede ReLU não tem motivo para ser simétrica. Isso vale para o código que já está no repositório. O PID não tem esse problema porque a lei dele é a mesma nos dois sentidos.

## 7. Custo no Arduino Uno

Ciclos do ATmega328P a 16 MHz, no simulador simavr, com avr-gcc 7.3.0. As outras linhas vêm do repositório e do estudo do fuzzy, na mesma trajetória.

| Controlador | Ciclos, média | Tempo |
|---|---|---|
| PID completo incremental | 4.178 | 0,26 ms |
| Fuzzy Sugeno de 3 entradas | 8.442 | 0,53 ms |
| Rede publicada, 3-8-1 | 17.607 | 1,10 ms |
| Rede final, 4-8-1 | 20.495 | 1,28 ms |

O pior caso da rede final foi 24.996 ciclos, ou 1,56 ms. Todos cabem na malha de 10 ms.

## 8. Estabilidade

Não há prova de estabilidade para a rede. O que existe aqui:

- Ms local de 1,43 na rede final e 1,47 no PID completo, no pior de três pontos. É uma medida linear, válida perto do equilíbrio.
- Integrador com anti-windup, que tira o erro em regime **enquanto** a rede responde à integral. O giro ao contrário mostra que essa condição pode falhar.
- Nos 1.000 motores sorteados, o erro médio no meio segundo final de cada patamar ficou em até 1,0 % da velocidade máxima, igual ao do PID completo.

Lawrence e colegas [1] também apontam estabilidade e quantidade de ensaios como as dificuldades do reforço em processo real.

## 9. Passo a passo para auditoria

Dependências no `requirements.txt` da raiz. Os comandos rodam dentro desta pasta.

| Passo | Comando | O que conferir | Tempo |
|---|---|---|---|
| 1 | refaça as contas das seções 2 e 3 com calculadora | 0,7 e −0,7, −0,5, 85 e 157 dias | 10 min |
| 2 | `python conferir.py` | termina em "Tudo conferido." | menos de 1 min |
| 3 | `python testar.py` | refaz os CSVs e o `resumo.md` | cerca de 1 min |
| 4 | `python figura.py` | as duas figuras | segundos |
| 5 | `python treino.py` | refaz `resultados/politicas.json` | cerca de 1 h em 4 núcleos |
| 6 | `python rival.py` | refaz `resultados/rival.json` | cerca de 6 min em 4 núcleos |
| 7 | `python gerar_c.py` e os comandos no topo de `custo_uno/medir.c` | ciclos da seção 7 | 1 min |

**O que o `conferir.py` refaz por outro caminho.** O segundo caminho calcula a rede neurônio por neurônio, amostra por amostra, com o motor do `motorlib`.

| Nº | Verificação | Diferença encontrada |
|---|---|---|
| 1 | rede publicada contra o código do `motorlib` | 9×10⁻¹⁵ V |
| 2 | PID publicado contra o código do `motorlib` | 5×10⁻¹⁵ V |
| 3 | todas as políticas, neurônio por neurônio | 6×10⁻¹⁴ V |
| 4 | custo gravado contra o recalculado, sem penalidades | 0 |
| 5 | ganhos locais contra diferença finita | 4×10⁻⁹ |
| 6 | gradiente estimado contra o exato | 0,9 erro padrão |
| 7 | teste em motores novos, por fora e contra o CSV | 4×10⁻⁷ |
| 8 | limite de Ms | nenhuma violação |
| 9 | limite de passagem do alvo da 3ª rodada | nenhuma violação |
| 10 | código C em float contra Python | 4×10⁻⁵ V |
| 11 | rede publicada girando ao contrário, com o `motorlib` | 7×10⁻⁶ da velocidade máxima |

**De onde sai cada número**

| Número | Arquivo em `resultados/` |
|---|---|
| pesos, custo e curva de cada semente | `politicas.json` |
| rivais reajustados | `rival.json` |
| seção 1 | `pares.csv` e `motores.csv` |
| seção 5 | `ajuste.csv`, `politicas.json`, `pares.csv`, `motores_partida.csv`, `trechos.csv`, `passagem.csv` |
| 6.1 | `sementes.csv` e `iteracoes.csv` |
| 6.3 a 6.5 | `ganhos_locais.csv`, `trechos.csv`, `nominal.csv`, `sem_ruido.csv`, `ruido_4x.csv`, `quantizado.csv`, `fora_da_faixa.csv` |

As três sementes da rede final foram treinadas de novo em outra pasta e devolveram os mesmos pesos, sem diferença em nenhuma casa. Em outro computador a última casa pode variar, e com muitas iterações isso pode levar a uma rede um pouco diferente.

## 10. Limites

- Um motor didático, linear fora da saturação. Sem não linearidade para aprender, sobra pouco espaço para a rede. Numa planta com atrito ou zona morta o resultado pode ser outro.
- Um só algoritmo. Métodos ator-crítico, como TD3 e PPO, não foram testados.
- Uma só arquitetura, 8 neurônios ReLU, com poucas sementes: 8 na 1ª rodada e 3 nas outras.
- O PID incremental e o fuzzy foram reajustados na régua da 2ª rodada, sem o limite da 3ª. O fuzzy passa do alvo em até 17,5 % nas descidas, então o empate com ele não é em condições iguais. As sementes do fuzzy também variaram bastante, sinal de que a busca dele pode não ter terminado.
- O filtro de 0,10 s é fixo nas redes. Para o PID completo, testei 0,03 a 0,18 s, e o melhor (0,14 s) só baixa o custo de 0,798 para 0,793.
- Os motores de teste vêm do mesmo tipo de sorteio do treino, com outras sementes.

## 11. Fontes

**Consultadas no texto, nas partes usadas aqui**

1. Lawrence, N. P.; Forbes, M. G.; Loewen, P. D.; McClement, D. G.; Backström, J. U.; Gopaluni, R. B. Deep reinforcement learning with shallow controllers: An experimental application to PID tuning. *Control Engineering Practice*, 2022. https://arxiv.org/abs/2111.07171
2. Sehnke, F. *Efficient Baseline-free Sampling in Parameter Exploring Policy Gradients: Super Symmetric PGPE*. arXiv:1312.3811, 2013. Seções 2.1 a 2.3. https://arxiv.org/abs/1312.3811
3. Recht, B. *A Tour of Reinforcement Learning: The View from Continuous Control*. arXiv:1806.09460, 2018. https://arxiv.org/abs/1806.09460

**Só resumo ou citação em outro trabalho**

4. Sehnke, F. e colegas. Parameter-exploring policy gradients. *Neural Networks*, 2010. É o artigo original do PGPE. O texto não abriu, e as equações vieram de [2].
5. Mania, H.; Guy, A.; Recht, B. *Simple random search provides a competitive approach to reinforcement learning*. arXiv:1803.07055, 2018. Só o resumo. https://arxiv.org/abs/1803.07055
