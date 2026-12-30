# Um fuzzy mais bem desenhado contra o PID

**Tudo aqui é simulação**, no motor didático do repositório. Nada foi medido em bancada.

## 1. Pergunta e resposta

Nos comentários do post, o Marco Antônio escreveu que um fuzzy bem projetado sempre supera o PID e que, se o fuzzy saiu pior, foi mal projetado. Ele citou Sugeno de ordem zero, forma incremental e uma entrada a mais. Este estudo projeta esse fuzzy e o compara com um PID ajustado com o mesmo cuidado.

**Resposta.** Ele tem razão sobre o fuzzy publicado, que era mal projetado. O "sempre" não se confirmou. Quando o PID recebe os mesmos recursos, quase toda a vantagem some.

Erro acumulado (IAE) em 1.000 motores sorteados que não entraram em nenhum ajuste:

| Comparação | Diferença no erro | Ganha em |
|---|---|---|
| Fuzzy novo contra o fuzzy publicado | −41,5 % | 1.000 de 1.000 |
| Fuzzy novo contra o PID publicado | −22,5 % | 1.000 de 1.000 |
| PID completo contra o PID publicado | −20,7 % | 990 de 1.000 |
| **Fuzzy novo contra o PID completo** | **−2,3 %** | **605 de 1.000** |

- O fuzzy novo tem 75 regras e 41 números para ajustar. O PID completo tem 5.
- No Arduino Uno ele custa 0,53 ms por cálculo, contra 0,26 ms do PID completo.
- **Ajustado com poucos ensaios, o fuzzy engana.** Ele ficou 7 % melhor que o PID nos ensaios do ajuste e 56 % pior em ensaios novos.

![Respostas](respostas.png)

"PID completo" é um PID com três recursos de livro que o publicado não usava: peso na referência, filtro na medição e derivada de fato ativa.

## 2. O que havia de errado no fuzzy publicado

**Ele parte de zero volt.** O PID aplica na primeira amostra, com referência de 0,799 rad/s:

```
Kp·e + Ki·Ts·e = 13,40·0,799 + 27,42·0,01·0,799 = 10,71 + 0,22 = 10,93 V
```

O fuzzy publicado inicia `e_prev` com o próprio erro, então não enxerga o degrau. A saída só cresce por incrementos, e o maior possível é o maior valor da tabela vezes Ku:

```
du máximo = 0,8333·0,6416 = 0,535 V por amostra
tempo mínimo até 12 V = 12/0,535 = 22,4, ou 23 amostras = 0,23 s
```

Na simulação ele chega a 12 V perto de 0,35 s. Dar a ele esse salto inicial e reajustar os três ganhos reduz o erro em 26 % nos 300 motores da seção 6, sem mexer em nenhuma regra.

**As escalas prendem.** São só três ganhos. Um Kde grande o bastante para reagir a variações pequenas satura a entrada quando a referência muda. No reajuste com o salto inicial, Ke parou no limite inferior da busca.

## 3. O fuzzy projetado

### 3.1 Estrutura

Sugeno de ordem zero [1, 2]: a conclusão de cada regra é uma constante, aqui em volts, e a saída é a média ponderada. Forma incremental:

```
u[k] = sat( u[k−1] + F(e, d, a) )
e = r − yf                                     erro
d = b·(r[k] − r[k−1]) − (yf[k] − yf[k−1])      variação, com peso b na referência
a = −(df[k] − df[k−1])                         a entrada extra, variação da derivada filtrada
```

- **Conjuntos:** 5 triângulos em e, 5 em d e 3 em a, cruzando em 0,5. O universo de e e d vai até 1,199 rad/s, a velocidade máxima. O de a vai até 5 rad/s².
- **E lógico** pelo produto.
- **Base ímpar:** F(−e, −d, −a) = −F(e, d, a). Restam 37 constantes livres das 75.
- **yf** é a medição com filtro de primeira ordem de constante Tm.

A entrada extra corresponde ao termo derivativo do PID na forma incremental. É a estrutura de três entradas que Mann analisa em sua tese [3, cap. 3], que também registra o custo em número de regras.

### 3.2 O PID está dentro do fuzzy

Este é o ponto teórico central. Em duas entradas, tome regras com constantes c_ij = α·e_i + β·d_j, onde e_i e d_j são os picos dos triângulos. Entre dois picos vizinhos, a pertinência de e é (1 − t) e t, com e = (1 − t)·e_i + t·e_(i+1). Para d vale o mesmo, com s. Os quatro pesos somam 1, então:

```
F = Σ w_ij·(α·e_i + β·d_j)
  = α·[(1 − t)·e_i + t·e_(i+1)] + β·[(1 − s)·d_j + s·d_(j+1)]
  = α·e + β·d
```

Com α = Ki·Ts e β = Kp, isso é **exatamente** o PI incremental. A terceira entrada acrescenta Kd·a do mesmo jeito. O resultado é conhecido: Galichet e Foulloy [4] tratam a equivalência para Sugeno, Mizumoto [5] mostra que o produto com soma realiza o PID e que o min-max de Mamdani não realiza, e Jantzen [6] lista as mesmas condições de projeto.

Duas consequências:

1. **Nos ensaios usados no ajuste, o melhor fuzzy nunca perde do melhor PID**, porque o PID é um caso particular dele. Jantzen usa esse argumento para dizer que o desempenho é pelo menos igual.
2. Isso **não vale para ensaios novos**. Jantzen também avisa que a tabela não linear pode superar o PID, mas depende do processo e da não linearidade escolhida.

### 3.3 Conta à mão

Kp = 13,4, Ki = 27,4, Ts = 0,01 s, picos em 0,10 (e) e 0,05 (d). Entrada: e = 0,04 e d = −0,02.

```
Pertinências   e: zero 0,6    positivo pequeno 0,4
               d: zero 0,6    negativo pequeno 0,4
Constantes     e pequeno: 27,4·0,01·0,10 = 0,0274 V      d pequeno: 13,4·0,05 = 0,67 V

Regra (e zero, d negativo)       0,6·0,4 = 0,24     constante −0,6700     −0,160800
Regra (e zero, d zero)           0,6·0,6 = 0,36     constante  0           0
Regra (e positivo, d negativo)   0,4·0,4 = 0,16     constante −0,6426     −0,102816
Regra (e positivo, d zero)       0,4·0,6 = 0,24     constante  0,0274     +0,006576
Soma                             1,00                                     −0,257040 V

PI direto   27,4·0,01·0,04 + 13,4·(−0,02) = 0,01096 − 0,268 =             −0,257040 V
```

## 4. O rival: um PID com os mesmos recursos

O fuzzy novo ganhou peso na referência, filtro e uma entrada derivativa. Compará-lo com um PID sem isso mediria os recursos, e não a lógica fuzzy. O PID completo usa as mesmas entradas:

```
du = Ki·Ts·e + Kp·d + Kd·a          parâmetros: Kp, Ki, Kd, b, Tm
```

O peso b dá dois graus de liberdade, e o filtro na medição limita o ganho em alta frequência. Os dois estão em Åström e Hägglund [7, seções 3.3 e 3.4], assim como a forma incremental [7, seção 3.5].

**Por que essa cautela.** Gessing [8] refez as demonstrações de fuzzy contra PID da toolbox do MATLAB. O PID delas estava mal ajustado, e depois de reajustado ele ganhou. A tese de Mann [3, resumo] relata que o fuzzy ajustado por algoritmo genético ou por tentativa não superou o PID linear, e que o ajuste em dois níveis, que parte do PID, superou. Já a revisão de Kumar, Nakra e Mittal [9] conclui que o fuzzy PID é bem melhor que o clássico, resumindo trabalhos citados.

## 5. Ajuste com a mesma régua

```
minimizar   J = ½·(IAE_ref/IAE_ref do PID publicado + IAE_carga/IAE_carga do PID publicado)
sujeito a   sobressinal ≤ 5 % em cada ensaio
            atividade da tensão ≤ a do PID publicado
            Ms ≤ 1,6 na malha linearizada em torno do repouso
```

- Cada razão é calculada por ensaio, e depois vem a média. O PID publicado vale J = 1.
- **Atividade da tensão** é Σ|u[k] − u[k−1]|. É o que impede um controlador de ganhar só reagindo mais ao ruído.
- **Ms** é o maior valor de |1/(1 + L)|. No fuzzy, vale para pequenos desvios.
- Todos os ensaios têm o ruído do repositório, de 1,25 % da referência. O erro é medido na velocidade verdadeira.

**Procedimento.** Segue Jantzen [6]: ajustar o PID, montar o fuzzy linear igual a ele e só então soltar as regras. O último passo, que ele faz à mão, aqui é feito pelo CMA-ES [10], com três sementes. Fica a semente de menor J no ajuste, sem olhar o teste.

**Três rodadas**

| Rodada | Ensaios de ajuste | Regras do fuzzy |
|---|---|---|
| 1ª | 6, motor nominal, referências de 30, 67 e 90 % | livres |
| 2ª | 16, com motor em ±25 %, referência de 10 a 90 % e carga de 2 a 8 % sorteados | nenhuma inversão: mais erro nunca pede menos tensão. Picos de pelo menos 3 (e) e 2 (d) desvios do ruído |
| 3ª | 48, sorteados do mesmo jeito | as mesmas da 2ª |

A 2ª e a 3ª nasceram do fracasso do fuzzy na 1ª. O PID passou pelas três com os mesmos ensaios e limites.

**Ganhos do PID completo na 3ª rodada:** Kp = 41,97, Ki = 90,98, Kd = 4,191, b = 0,501, Tm = 0,100 s. O filtro parou no limite de busca, 0,10 s. Com o limite em 0,40 s ele iria a 0,107 s e J cairia só de 0,7369 para 0,7363. Os do fuzzy estão em `resultados/ganhos.json`.

## 6. Resultados

As tabelas completas estão em [`resultados/resumo.md`](resultados/resumo.md).

### 6.1 Quantos ensaios o fuzzy precisa

Fuzzy de três entradas dividido pelo PID completo da mesma rodada. Abaixo de 1, o fuzzy ganha.

| Rodada | No ajuste (J) | Em 300 motores novos (IAE) | Nas outras duas sementes (IAE) |
|---|---|---|---|
| 1ª, 6 ensaios | 0,929 | **1,558** | 1,558 e 1,376 |
| 2ª, 16 ensaios | 0,926 | 0,998 | 0,961 e 0,977 |
| 3ª, 48 ensaios | 0,933 | 0,983 | 0,969 e 0,970 |

A vantagem no ajuste é a mesma nas três rodadas, cerca de 7 %, e **não diz nada sobre o que acontece fora dele**. Na 1ª rodada o fuzzy foi 8,8 vezes pior que o PID publicado com referência de 10 %, que ele nunca tinha visto. É o mesmo problema da rede neural fora da faixa de treino, relatado em [`docs/ml_theory.md`](../../docs/ml_theory.md).

![Erro por referência](referencias.png)

### 6.2 Confirmação

Os 300 motores foram vistos entre uma rodada e outra, então deixaram de ser um teste isento. Por isso o resultado final vem de outro sorteio, de 1.000 motores, rodado depois de fechadas as escolhas:

| Razão de IAE | Média geométrica (IC 95 %) | O primeiro ganha em |
|---|---|---|
| Fuzzy de 3 entradas / PID completo | 0,977 (0,972 a 0,981) | 605 de 1.000 |
| Fuzzy de 2 entradas / PI completo | 0,980 (0,977 a 0,982) | 689 de 1.000 |
| Fuzzy de 2 entradas / PID completo | 1,055 (1,052 a 1,058) | 107 de 1.000 |
| PID completo / PID publicado | 0,793 (0,787 a 0,799) | 990 de 1.000 |

O intervalo cobre o sorteio dos motores, não a variação entre sementes do ajuste.

- **A entrada extra importa mais que a lógica fuzzy.** O PID completo, linear, ganha do fuzzy de duas entradas.
- A vantagem do fuzzy não sai de graça: nos 300 motores ele moveu a tensão 3,6 % mais que o PID completo.

### 6.3 Fora do combinado

J em relação ao PID publicado, com as referências de 30, 67 e 90 % no motor nominal:

| Situação | PID completo | Fuzzy de 3 entradas |
|---|---|---|
| 20 sementes novas de ruído | 0,779 | 0,771 |
| Sem ruído | 0,704 | 0,717 |
| Medição quantizada em 2 % e 1 amostra de atraso | 0,806 | 0,796 |
| Ruído 4 vezes maior | 1,287 | 1,251 |

**Com ruído 4 vezes maior, os dois perdem do PID publicado.** Os ganhos novos supõem o ruído do ajuste. Numa bancada, meça o ruído antes de reajustar.

### 6.4 Onde cada um ganha

- **Referência:** no exemplo da figura o fuzzy segura 12 V por mais tempo e depois freia. O PID precisa de b = 0,5 para não passar do ponto.
- **Perto do limite de tensão**, com referência de 90 %, o PID ganha: J de 0,884 contra 0,941.

## 7. A conclusão depende das escolhas?

**Limite de atividade da tensão**, refazendo o ajuste da 2ª rodada. Razão de IAE nos 300 motores, uma semente:

| Atividade permitida | Fuzzy de 2 entradas / PI completo | Fuzzy de 2 entradas / PID completo |
|---|---|---|
| metade | 0,982 | 0,970 |
| igual à do PID publicado | 0,941 | 1,023 |
| o dobro | 0,942 | 1,088 |

Com pouca atividade permitida o fuzzy de duas entradas passa o PID completo. Com muita, perde. O de três entradas não foi refeito aqui.

**Critério do repositório.** O `motorlib/tuning.py` usa uma só referência, ITAE e nenhum ensaio de carga. Por ele, com b = 1 e sem filtro:

| Controlador | Custo | Erro em 300 motores (PID = 1) |
|---|---|---|
| PID | 0,188 | 1 |
| Fuzzy Sugeno de 2 entradas | 0,079 | **6,2** |

O fuzzy corta o custo em 58 % e fica inútil. Como o critério não testa carga, ele aprendeu a quase não reagir em regime. **Um PID de três ganhos não tem liberdade para explorar essa brecha, e um fuzzy de 14 constantes tem.** Isso não muda os números já publicados, que valem para os controladores publicados.

**Otimizador.** A evolução diferencial do repositório parava em mínimos diferentes conforme a semente quando ajustava o fuzzy. Por isso entrou o CMA-ES. Mesmo assim o J do fuzzy de três entradas na 3ª rodada varia de 0,688 a 0,730 entre sementes, enquanto o do PID é sempre 0,737. Um fuzzy melhor pode existir.

## 8. Custo no Arduino Uno

Ciclos do ATmega328P a 16 MHz, medidos no simulador simavr com avr-gcc 7.3.0. Só a lei de controle.

| Controlador | Ciclos, média | Tempo | Constantes na flash |
|---|---|---|---|
| PID publicado | 3.882 | 0,24 ms | 3 ganhos |
| PID completo | 4.178 | 0,26 ms | 5 ganhos |
| Fuzzy publicado | 5.984 | 0,37 ms | tabela 21×21 |
| Sugeno de 2 entradas | 6.054 | 0,38 ms | 100 bytes |
| Sugeno de 3 entradas | 8.442 | 0,53 ms | 300 bytes |

Todos cabem na malha de 10 ms.

## 9. Passo a passo para auditoria

Dependências no `requirements.txt` da raiz. Os comandos rodam dentro desta pasta.

| Passo | Comando | O que conferir | Tempo |
|---|---|---|---|
| 1 | refaça as contas das seções 2 e 3.3 com calculadora | 10,93 V, 23 amostras, −0,25704 V | 10 min |
| 2 | `python conferir.py` | termina em "Tudo conferido." | menos de 1 min |
| 3 | `python comparar.py` | refaz os CSVs e o `resumo.md` da seção 6 | cerca de 1 min |
| 4 | `python figura.py` | as duas figuras | segundos |
| 5 | `python sintonia.py` | refaz `resultados/ganhos.json` | 22 min em 4 núcleos |
| 6 | `python sensibilidade.py` | seção 7 | cerca de 5 min em 4 núcleos |
| 7 | `python gerar_c.py` e os comandos no topo de `custo_uno/medir.c` | ciclos da seção 8 | 1 min |

**O que o `conferir.py` refaz por outro caminho.** O segundo caminho reescreve as leis amostra por amostra e calcula cada regra pela definição.

| Nº | Verificação | Diferença encontrada |
|---|---|---|
| 1 | Sugeno linear contra a fórmula do PI, 10.201 pontos | 5×10⁻¹⁵ V |
| 2 | conta da seção 3.3 | 0 |
| 3 | PID e fuzzy publicados contra o código do `motorlib` | 1×10⁻¹⁵ rad/s |
| 4 | controladores ajustados contra as 25 ou 75 regras uma a uma | 1×10⁻¹³ V |
| 5 | motor contra integrador contínuo DOP853 | 6×10⁻¹⁵ rad/s |
| 6 | J gravado contra J recalculado | 0 |
| 7 | limites do ajuste | nenhuma violação |
| 8 | regras invertidas na 2ª e na 3ª rodada | nenhuma |
| 9 | tensão extra em regime com carga contra R·T/K = 1·0,006/0,01 = 0,6 V | 8×10⁻⁶ V |
| 10 | critério do repositório contra o custo publicado | 6×10⁻¹⁶ |
| 11 | IAE de 15 motores contra o CSV | 4×10⁻⁶, relativo |
| 12 | código C em float contra Python | 3×10⁻⁵ V |

**De onde sai cada número**

| Número | Arquivo em `resultados/` |
|---|---|
| ganhos e J (5) | `ganhos.json` |
| rodadas e sementes (6.1) | `sementes.csv` e `referencias.csv` |
| confirmação (1 e 6.2) | `confirmacao.csv` |
| 300 motores (2 e 6.2) | `motores.csv` |
| outras situações (6.3) | `ruido_novo.csv`, `sem_ruido.csv`, `ruido_4x.csv`, `quantizado.csv` |
| seção 7 | `sensibilidade.json` |

O ajuste completo foi refeito do zero em outra pasta e devolveu os mesmos ganhos, sem diferença em nenhuma casa. Em outro computador a última casa pode variar, e com muitas gerações isso pode levar a outro mínimo do fuzzy.

## 10. Limites

- Um motor didático, linear fora da saturação, com parâmetros em ±25 %. Os percentuais valem para ele.
- **O motor linear favorece o PID.** Numa planta que muda de comportamento o resultado pode ser outro. No [estudo do forno](../forno_nao_linear/nota.md), quem fez diferença foi enxergar a temperatura.
- Uma só família de fuzzy: 5×5×3, triângulos, base ímpar. Outra entrada extra, como a tensão anterior, não foi testada.
- Ms é uma medida local. Para o fuzzy não há aqui prova de estabilidade global, só as simulações.
- Os motores de teste vêm do mesmo tipo de sorteio da 2ª e da 3ª rodada, com outras sementes e quatro mudanças de referência e de carga em cada ensaio.
- O limite de sobressinal vale nos ensaios de ajuste. Nos 300 motores, passaram de 5 % na partida 16 vezes com o fuzzy e 9 com o PID completo.

## 11. Fontes

**Consultadas no texto, nas partes usadas aqui**

2. MathWorks. *Mamdani and Sugeno Fuzzy Inference Systems*. Definição de ordem zero e média ponderada. https://www.mathworks.com/help/fuzzy/types-of-fuzzy-inference-systems.html
3. Mann, G. K. I. *Systematic Analysis and Design of Fuzzy Logic Controllers for Process Control*. Tese de doutorado, Memorial University of Newfoundland, 1999. Lidos o resumo e parte do capítulo 3. O capítulo 6, dos testes, não abriu. https://research.library.mun.ca/10973/1/Mann_GeorgeKI.pdf
6. Jantzen, J. *Tuning of Fuzzy PID Controllers*. Relatório 98-H 871, Technical University of Denmark, 1998. https://www.cic.ipn.mx/~pescamilla/ContInt/Jantzen1998.pdf
7. Åström, K. J.; Hägglund, T. *Advanced PID Control*. ISA, 2006. Capítulo 3. https://skoge.folk.ntnu.no/puublications_others/books/%C3%85strom-2006_Advanced%20PID%20Control/3.PID%20Control.pdf
8. Gessing, R. S. Whether the Spreaded Good Opinion About Fuzzy Controllers is Justified. 17th IFAC World Congress, 2008. São três demonstrações de um tanque, e o autor não otimizou os fuzzy. https://skoge.folk.ntnu.no/prost/proceedings/ifac2008/data/papers/0536.pdf
9. Kumar, V.; Nakra, B. C.; Mittal, A. P. A Review on Classical and Fuzzy PID Controllers. *International Journal of Intelligent Control and Systems*, 16(3), 170–181, 2011. https://scispace.com/pdf/a-review-on-classical-and-fuzzy-pid-controllers-12yrgfti20.pdf

**Resumo ou citação em outro trabalho, sem acesso ao texto**

1. Takagi, T.; Sugeno, M. Fuzzy identification of systems and its applications to modeling and control. *IEEE Transactions on Systems, Man, and Cybernetics*, 15(1), 116–132, 1985.
4. Galichet, S.; Foulloy, L. Fuzzy controllers: synthesis and equivalences. *IEEE Transactions on Fuzzy Systems*, 3(2), 140–148, 1995. O resultado foi lido na habilitação de Galichet, Université de Savoie, 2001, seção IV.5. https://projects.listic.univ-smb.fr/hdr/HDR_Galichet.pdf
5. Mizumoto, M. Realization of PID controls by fuzzy control methods. IEEE International Conference on Fuzzy Systems, 1992, 709–715. Só o resumo. https://scilit.com/publications/793f57e4321002dd4c3d634218dfd6bd
10. Hansen, N. The CMA Evolution Strategy: A Tutorial. arXiv:1604.00772, 2016. O texto não foi aberto. https://arxiv.org/abs/1604.00772
