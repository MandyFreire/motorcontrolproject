# Tempo morto no forno: PID bem ajustado contra preditor de Smith

**Tudo aqui é simulação.** O forno é o modelo do [estudo anterior](../forno_nao_linear/nota.md), com valores escolhidos e declarados lá. O tempo morto também é uma escolha deste estudo, não a medida de um forno real.

## 1. Pergunta e resposta

Nos comentários do post, Luciano e Marco Antônio lembraram do tempo morto e do uso de preditor. O estudo do forno não tinha nenhum dos dois. As perguntas são três: quanto atraso o PID aguenta, se o preditor resolve e quanto ele ganha de um PID que foi reajustado para o atraso.

**Resposta.** O preditor ajuda, mas boa parte da fama dele vem de comparar com um PID que ninguém reajustou.

| Tempo morto de 240 s | Critério J (menor é melhor) | Acomodação de 500 para 600 °C | Erro de atraso que aguenta |
|---|---|---|---|
| PID com os ganhos de antes, sem reajuste | instável | não acomoda | já é instável |
| Smith com esses mesmos ganhos | 0,82 | 1.154 s | +25 % ou −23 % |
| PID reajustado | 1,14 | 1.608 s | +226 %, e qualquer redução |
| Smith com PID, mesma robustez do PID reajustado | 0,99 | 1.739 s | +200 %, e qualquer redução |

- O PID ajustado sem tempo morto aguenta cerca de 60 s de atraso, e isso se calcula à mão (seção 4.1).
- O preditor deixa usar os ganhos antigos com qualquer atraso testado, **desde que o modelo acerte o atraso**. A tolerância cai para 5 % com 960 s.
- Com a mesma robustez exigida dos dois, o Smith com PID melhora o critério de 7 a 13 %, conforme o atraso.
- Um PID calculado à mão pela regra SIMC fica perto do PID otimizado entre 120 e 480 s.

![Respostas](respostas.png)

## 2. O que é tempo morto e o que o preditor faz

Tempo morto é o intervalo em que o comando já mudou e a medição ainda não mostra nada. Em Laplace é um fator e^(−sL). Ele não altera o ganho em nenhuma frequência e atrasa a fase em ω·L radianos. É por isso que ele tira estabilidade.

O preditor de Smith, de 1957 [1], põe um modelo do processo dentro do controlador. Com P(s) = G(s)·e^(−sL):

```
sinal que o PID recebe:   v = y + Gm·u − Gm·e^(−s·Lm)·u                          (1)
```

y é a medição. Gm·u é o que o modelo diz que já está a caminho, e Gm·e^(−s·Lm)·u é a parte que já deveria ter aparecido. Se o modelo é exato, y cancela o último termo e sobra v = G·u: o PID enxerga o processo **sem** o tempo morto. A resposta à referência fica [2, eq. 8.2]

```
Y/R = [C·G/(1 + C·G)]·e^(−sL)                                                     (2)
```

O atraso sai da equação característica 1 + C·G = 0. A revisão de Normey-Rico e colegas [3, seção 3] trata essa propriedade como o ponto de partida dos compensadores de tempo morto. O atraso continua existindo na resposta, só deixa de ameaçar a estabilidade.

**E se o modelo erra o atraso?** O cancelamento falha e o tempo morto volta à equação característica:

```
1 + C·Gm·(1 − e^(−s·Lm)) + C·G·e^(−sL) = 0                                        (3)
```

É a equação (3) que este estudo usa para medir quanto erro cada controlador tolera.

## 3. Modelo

O forno é o de três corpos com radiação, equações (1) a (3) da nota anterior. O tempo morto entra entre a potência pedida e a que chega à resistência:

```
u_efetivo(t) = u(t − L)        L = 30, 60, 120, 240, 480 e 960 s
```

A sintonia usa o forno linearizado em 550 °C, com os números da seção 4.3 da nota anterior mais o termopar:

```
P(s) = 1.199·e^(−sL) / [(730,1·s + 1)(69,5·s + 1)(10·s + 1)]       [°C por unidade de u]
```

A razão L/τ1 vai de 0,04, em que a inércia domina, a 1,3, em que o atraso domina. **Os testes da seção 6 usam o forno não linear.**

**Discretização exata.** Os três polos são reais e distintos, então P é a soma de três modos de primeira ordem. Com amostragem h = 1 s e u constante entre amostras:

```
xi[n+1] = ai·xi[n] + (1 − ai)·ri·u[n − d]      y = x1 + x2 + x3
ai = e^(−h/τi)      ri = k·τi²/[(τi − τj)(τi − τm)]      d = L/h
```

O tempo morto vira uma fila de d posições, sem aproximação de Padé. Isso importa: em uma caldeira real de 200 MW com tempo morto de 116 a 125 s, o Smith com Padé passou cerca de 20 % da referência no degrau [4].

## 4. Duas contas à mão que explicam quase tudo

### 4.1 Quanto atraso o PID antigo aguenta

Ganhos do estudo anterior para 500→600 °C, sem tempo morto: Kp = 0,01181, Ki = 2,334×10⁻⁵, Kd = 0,2296, filtro de 10 s. A margem de tempo morto é a margem de fase dividida pela frequência de cruzamento [5, eq. 11]. Em ω = 0,01426 rad/s:

```
Processo   |G| = 1.199/(10,46 · 1,408 · 1,010)  = 80,6
           fase = −(84,5° + 44,7° + 8,1°)       = −137,3°

PID        Ki/ω = 0,001637
           derivada = 0,2296·jω/(1 + j·10ω)      = 0,000458 + j·0,003209
           C = 0,012268 + j·(0,003209 − 0,001637)
           |C| = 0,01237       fase = +7,3°

Conferência  |C·G| = 0,01237 · 80,6 = 1,00       é mesmo o cruzamento

Margem de fase = 180 − 137,3 + 7,3 − 0,4 (meia amostra) = 49,6° ≈ 0,865 rad
Tempo morto tolerado = 0,865/0,01426 ≈ 61 s
```

A simulação concorda. No forno não linear, com 30 s o PID antigo ainda acomoda, com 60 s fica oscilando e com 120 s a oscilação não morre.

### 4.2 O piso do preditor

Uma perturbação de carga em degrau, de tamanho q na entrada do processo, só some quando o integrador compensa −q. Somando a lei do PID do início ao fim, a proporcional e a derivada voltam a zero e sobra Ki·∫v dt = q. No PID, v = y. No Smith, pela equação (1), ∫v = ∫y − k·L·q. Logo:

```
PID:     ∫y dt = q/Ki
Smith:   ∫y dt = k·L·q + q/Ki                                                     (4)
```

Essa é a equação 8.11 de Åström e Hägglund [2]. O termo k·L é do processo: **nenhum ganho dentro do Smith o reduz**. Com L = 240 s e q = 1/k (um degrau que levaria a temperatura a mudar 1 °C):

```
PID reajustado      1/(1.199 · 1,672×10⁻⁶)          = 499 °C·s
Smith com PID       240 + 1/(1.199 · 4,433×10⁻⁶)
                  = 240 + 188                         = 428 °C·s      (−14 %)
```

O Ki do Smith é 2,7 vezes maior, e o erro cai só 14 %. O resto é o piso.

## 5. Sintonia com a mesma régua

Comparar um Smith agressivo com um PID manso não diz nada sobre o preditor. Grimholt e Skogestad [5] e Ingimundarson e Hägglund [6] comparam com a mesma robustez, e aqui é igual.

**Robustez.** Mst é o maior valor entre os picos de |S| e |T|, com S = 1/(1 + PC) e T = PC/(1 + PC) [5, eq. 8 a 10]. O limite usado é Mst ≤ 1,6, próximo do 1,59 de [5].

**Critério.** Segue a forma do estudo anterior:

```
minimizar  J = ½·(IAE_ref/IAE_ref0 + IAE_carga/IAE_carga0) + 10·média|Δu|
sujeito a  Mst ≤ 1,6     sobressinal na referência ≤ 5 %     malha estável
```

- IAE_ref0 e IAE_carga0 são os menores valores que um PID alcança em cada ensaio sozinho, com os mesmos limites. É a normalização de [5], com PID no lugar de PI. **J só se compara dentro da mesma coluna de L.**
- média|Δu| é a variação de potência por amostra causada por ruído de 0,5 °C no termopar, com o peso do estudo anterior.
- Mst baixo não garante estabilidade. O otimizador conta as voltas de Nyquist da equação (3) em cada candidato. Na primeira versão isso faltava, e ele escolhia malhas instáveis com Mst de 1,1.

**Três leis**, com otimizador, critério e limites iguais: PID, Smith com PI (a versão clássica) e Smith com PID. As duas últimas têm ainda o modelo interno, que aqui começa exato.

| L (s) | J do PID | J do Smith + PI | J do Smith + PID | Ganho do Smith + PID |
|---|---|---|---|---|
| 30 | 1,40 | 1,67 | 1,30 | 7 % |
| 60 | 1,27 | 1,24 | 1,12 | 12 % |
| 120 | 1,19 | 1,08 | 1,03 | 13 % |
| 240 | 1,14 | 1,03 | 0,99 | 13 % |
| 480 | 1,12 | 1,03 | 0,99 | 11 % |
| 960 | 1,11 | 1,07 | 1,02 | 8 % |

Uma segunda semente do otimizador deu o mesmo J, com diferença menor que 0,01 %. Os ganhos estão em `resultados/ganhos.json`.

### 5.1 PID à mão, pela regra SIMC

A regra de Skogestad [7] com τc igual ao tempo morto efetivo, para L = 240 s:

```
θ  = 240 + 10/2 + 1/2 = 245,5 s        τ2' = 69,5 + 10/2 = 74,5 s
Kc = 730,1/(1.199 · 2 · 245,5) = 0,001240
τI = min(730; 8 · 245,5) = 730 s       τD = 74,5 s
Kp = Kc·(1 + τD/τI) = 0,001367     Ki = Kc/τI = 1,70×10⁻⁶     Kd = Kc·τD = 0,0924
```

O otimizador achou Kp = 0,001439, Ki = 1,672×10⁻⁶ e Kd = 0,131. O J da regra é 1,13, com Mst de 1,61 e sobressinal um pouco acima do limite, por isso empata com o ótimo. Com 960 s a regra perde 15 %. Com 30 s ela fica rápida demais, com Mst de 2,27.

## 6. Testes no forno não linear

Todas as tabelas estão em [`resultados/resumo.md`](resultados/resumo.md).

### 6.1 Atraso conhecido

**IAE de 500 para 600 °C (°C·s)**

| Controlador | 30 s | 60 s | 120 s | 240 s | 480 s | 960 s |
|---|---|---|---|---|---|---|
| PID sem reajuste | 15.471 | 60.461 | 234.523 | 573.719 | 1.174.906 | 2.377.863 |
| Smith com os ganhos antigos | 11.517 | 15.223 | 23.376 | 37.742 | 62.570 | 111.747 |
| PID reajustado | 16.194 | 21.669 | 33.628 | 56.778 | 97.629 | 171.896 |
| Smith + PI | 17.897 | 20.756 | 31.697 | 51.621 | 91.249 | 172.631 |
| Smith + PID | 14.713 | 16.737 | 29.377 | 49.465 | 84.197 | 152.972 |
| PID SIMC à mão | 14.479 | 24.232 | 34.807 | 59.047 | 106.318 | 201.874 |

Os números do PID sem reajuste a partir de 60 s dependem da duração do ensaio, porque a oscilação continua.

**Porta entreaberta a 550 °C, perda 30 % maior, IAE (°C·s)**

| Controlador | 30 s | 60 s | 120 s | 240 s | 480 s | 960 s |
|---|---|---|---|---|---|---|
| Smith com os ganhos antigos | 4.552 | 6.629 | 10.790 | 19.118 | 35.776 | 69.083 |
| PID reajustado | 7.195 | 12.233 | 20.535 | 34.516 | 60.775 | 110.118 |
| Smith + PID | 7.382 | 11.742 | 17.421 | 29.680 | 55.031 | 106.423 |

- O maior desvio com a porta quase não muda entre os controladores quando o atraso é longo: 46,1 a 48,6 °C com 960 s. Antes de L segundos nenhum deles consegue agir.
- No tempo de acomodação o Smith + PID nem sempre ganha. Com 120 s ele leva 1.098 s contra 776 s do PID, porque passa 2,5 °C e volta devagar, com a faixa em ±2 °C.

### 6.2 O modelo erra o atraso

**IAE de 500 para 600 °C, L do modelo = 960 s (°C·s)**

| Atraso real | −25 % | −10 % | certo | +10 % | +25 % |
|---|---|---|---|---|---|
| Smith com os ganhos antigos | 748.569 | 311.298 | 111.747 | 334.657 | 765.696 |
| PID reajustado | 158.303 | 160.043 | 171.896 | 188.886 | 216.645 |
| Smith + PID | 152.950 | 152.967 | 152.972 | 163.179 | 191.329 |

O Smith com os ganhos antigos é o melhor com o atraso certo e o pior com 10 % de erro, **para mais ou para menos**. Um atraso menor que o do modelo também desestabiliza. O Smith ajustado com Mst ≤ 1,6 não tem esse problema.

### 6.3 Tolerância ao erro de atraso

| Controlador | 60 s | 120 s | 240 s | 480 s | 960 s |
|---|---|---|---|---|---|
| Smith com os ganhos antigos, para mais | 161 % | 125 % | 25 % | 13 % | 5 % |
| Mst desse mesmo Smith | 1,97 | 2,17 | 2,20 | 2,11 | 2,18 |
| PID reajustado, para mais | 282 % | 251 % | 226 % | 204 % | 183 % |
| Smith + PID, para mais | 269 % | 235 % | 200 % | 181 % | 177 % |

O Mst do Smith rápido fica perto de 2,2 de 120 a 960 s, e a tolerância cai de 125 para 5 %. **O Mst sozinho não avisa.** Åström e Hägglund [2, seção 8.3] fazem o mesmo alerta para as margens de ganho e de fase, e mostram um Smith com 7 % de margem de atraso.

### 6.4 200 fornos diferentes

Capacidades, trocas, perdas, termopar e tempo morto sorteados em ±25 %, com ruído. Os controladores não sabem de nada.

| L (s) | Controlador | IAE mediano | IAE no percentil 95 | Oscilando no fim |
|---|---|---|---|---|
| 240 | Smith com os ganhos antigos | 47.230 | 125.299 | 34 de 200 |
| 240 | PID reajustado | 59.755 | 75.424 | 0 |
| 240 | Smith + PID | 51.959 | 67.386 | 0 |
| 960 | Smith com os ganhos antigos | 396.055 | 823.140 | 168 de 200 |
| 960 | PID reajustado | 186.156 | 237.807 | 0 |
| 960 | Smith + PID | 171.420 | 210.865 | 0 |

"Oscilando" é variar mais de 10 °C nos últimos 2.000 s. A vantagem do Smith + PID sobre o PID se mantém com o forno errado: 13 % na mediana com 240 s e 8 % com 960 s.

### 6.5 Longe de 550 °C

Os ganhos e o modelo interno foram feitos em 550 °C. De 200 para 300 °C todos passam muito da referência, 50 °C no PID e no Smith + PID com 240 s. **O preditor não corrige a mudança do forno com a temperatura.** Isso é trabalho da tabela de ganhos do estudo anterior, e juntar as duas coisas não foi testado.

## 7. A conclusão depende das escolhas?

**Exigência de robustez.** A sintonia foi refeita com Mst de 1,3 a 2,2, em L = 960 s:

| Mst máximo | J do PID | J do Smith + PID | Atraso a mais que o PID aguenta | que o Smith + PID aguenta |
|---|---|---|---|---|
| 1,4 | 1,28 | 1,23 | 216 % | 210 % |
| 1,6 | 1,11 | 1,02 | 183 % | 177 % |
| 1,8 | 1,08 | 0,85 | 182 % | 66 % |
| 2,0 | 1,08 | 0,71 | 182 % | 18 % |

![A troca](troca.png)

Afrouxar a robustez quase não melhora o PID. No Smith melhora bastante, e a tolerância despenca. **O ganho grande do preditor existe e é pago em conhecer o atraso.** Com L = 240 s a queda é mais suave: Mst de 2,0 dá J de 0,81 e tolerância de 164 %.

**Sem o limite de sobressinal e sem o termo de ruído**, com Mst ≤ 1,6:

| L (s) | J do PID | J do Smith + PI | J do Smith + PID | Tolerância do Smith + PID |
|---|---|---|---|---|
| 60 | 1,00 | 1,16 | 0,85 | +205 % |
| 240 | 1,02 | 1,02 | 0,84 | +145 % |
| 960 | 1,03 | 1,06 | 0,87 | +21 % |

Aqui o PID empata com o Smith + PI ou ganha dele. Na seção 5 o Smith + PI ganhava a partir de 60 s, então **a ordem entre PID e Smith + PI depende do critério**. A vantagem do Smith + PID sobre o PID aparece nos dois casos e sobe para 15 a 18 %.

## 8. O que a literatura diz

| Trabalho | O que conclui | Aqui |
|---|---|---|
| Grimholt e Skogestad, 2018 [5] | Com a mesma robustez, o PID em geral ganha do Smith com PI, e o Smith é muito mais sensível a erro de atraso. Recomendam esquecer o Smith | A sensibilidade aparece. PID contra Smith + PI depende do critério (seção 7). Eles não testaram o Smith com PID, que aqui foi o melhor |
| Ingimundarson e Hägglund, 2002 [6] | O PID vence quando a inércia domina, e o compensador vence em parte da faixa em que o atraso pesa mais | Mesma direção: o Smith + PI é o pior com 30 s |
| Åström e Hägglund, 2006 [2] | O piso k·L, a sensibilidade ao atraso e ganhos modestos sobre PI quando o atraso domina | Piso conferido numericamente |
| Hajdu e Insperger, 2013 [8] | O Smith pode ser sensível a erros muito pequenos de parâmetro, mesmo em planta estável. Citam as condições de Palmor, de 1980 | É o que ocorre com os ganhos antigos e 960 s |

**Em equipamento real.** Vodenčarević e Osmić [4] puseram um Smith com PI em uma caldeira de 200 MW, com constante de tempo de 88 a 110 s e tempo morto de 116 a 125 s, e relatam desempenho melhor que o do PI. Neacă e Neacă [9] usaram Smith em um forno resistivo de laboratório e relatam erro quadrático médio 32,65 % menor que o do PID. Nenhum dos dois iguala a robustez antes de comparar, até onde foi possível ler. Por isso esses números não se comparam com os 7 a 13 % daqui.

## 9. Passo a passo para auditoria

Dependências no `requirements.txt` da raiz. Os comandos rodam dentro desta pasta.

| Passo | Comando | O que conferir | Tempo em 4 núcleos |
|---|---|---|---|
| 1 | leia as seções 4.1, 4.2 e 5.1 com uma calculadora | 61 s, 499 e 428 °C·s, Kp = 0,001367 | 15 min |
| 2 | `python conferir.py` | termina em "Tudo conferido." | menos de 1 min |
| 3 | `python sintonia.py` | refaz `resultados/ganhos.json`, com o J da seção 5 | 1 min |
| 4 | `python comparar.py` | refaz os CSVs e o `resumo.md` da seção 6 | 1 min |
| 5 | `python sensibilidade.py` | tabelas da seção 7 | 1 min |
| 6 | `python figura.py` | as duas figuras | segundos |

A última casa decimal pode variar entre computadores.

**O que o `conferir.py` refaz por outro caminho**

| Nº | Verificação | Segundo caminho | Diferença encontrada |
|---|---|---|---|
| 1 | planta discreta | fórmula contínua do degrau de três polos | 3×10⁻¹⁴ |
| 2 | resposta por FFT, usada na sintonia | recursão no tempo, nos 18 ajustes | 1×10⁻⁸ |
| 3 | erro integrado simulado | equação (4), nos 18 ajustes | 6×10⁻¹³ |
| 4 | margem de tempo morto por Nyquist | raízes do polinômio característico antes e depois do limite | 0 erro em 14 casos |
| 5 | efeito do ruído em Δu | sorteio de 200.000 amostras | 0,01 % |
| 6 | robustez e IAE | tabela 1 de Grimholt e Skogestad [5] | ver abaixo |
| 7 | SIMC | conta da seção 5.1 | 0,05 % |
| 8 | forno não linear com atraso e Smith | equações e PID reescritos, integrador DOP853 | 2×10⁻⁷ °C |
| 9 | acomodação do CSV | trajetória do item 8 | 0 s |
| 10 | limites da sintonia | maior Mst e maior sobressinal dos 18 ajustes | dentro |

**Contra números publicados.** O código foi rodado com os ganhos da tabela 1 de [5], em três processos de primeira ordem. O Mst bate nas 6 linhas, com diferença de até 0,007. O IAE bate nas três linhas do PI e na do Smith com τ = 1, com diferença abaixo de 1 %.

**Uma diferença ficou sem explicação.** No Smith com τ = 8 e τ = 20, o IAE publicado difere do meu em até 7 %. Com carga, a equação (4) aplicada aos ganhos impressos dá 1,337 e 1,146. O código dá os mesmos valores, e a tabela traz 1,38 e 1,12. Como o IAE não pode ser menor que o erro integrado, 1,12 não combina com os ganhos impressos. A causa pode ser o tempo de simulação ou o método deles, mas isso é suposição.

**De onde sai cada número do texto**

| Número | Arquivo |
|---|---|
| ganhos, J e Mst (5) | `resultados/ganhos.json` e `margens.csv` |
| degrau e porta (6.1) | `resultados/degraus.csv` e `porta.csv` |
| atraso errado (6.2) | `resultados/erro_atraso.csv` |
| tolerância (6.3) | `resultados/margens.csv` |
| 200 fornos (6.4) | `resultados/fornos.csv` |
| outras temperaturas (6.5) | `resultados/faixas.csv` |
| seção 7 | `resultados/sensibilidade.json` |

## 10. Limites

- Forno e tempo morto são simulados e escolhidos. Os percentuais valem para este modelo.
- O tempo morto é constante em cada ensaio. Em processos com transporte de material ele costuma variar com a vazão, e isso não foi testado.
- As tolerâncias da seção 6.3 vêm do modelo linear em 550 °C, com só o atraso errado. A busca para em 300 %.
- O modelo interno do Smith começa exato. A seção 6.4 é a que mostra o caso com tudo errado.
- Só foi testado o Smith clássico. A revisão [3] descreve o Smith com filtro, feito para melhorar robustez e rejeição de perturbação, que pode ir melhor. MPC também trata tempo morto e ficou de fora.
- **Memória no Arduino Uno.** A fila do atraso guarda L/h valores. Com 960 s, amostragem de 1 s e 4 bytes por valor são 3.840 bytes, e o ATmega328P tem 2.048 de RAM. Seria preciso amostrar mais devagar ou guardar menos pontos. O custo de cálculo não foi medido.
- Os ganhos da seção 5 são para 550 °C.

## 11. Fontes

**Consultadas no texto, nas partes usadas aqui**

2. Åström, K. J.; Hägglund, T. *Advanced PID Control*. ISA, 2006. Capítulo 8, seções 8.2 a 8.4 e 8.7. https://skoge.folk.ntnu.no/puublications_others/books/%C3%85strom-2006_Advanced%20PID%20Control/8.Predictive%20Control.pdf
3. Normey-Rico, J. E.; Santos, T. L. M.; Flesch, R. C. C.; Torrico, B. C. Control of dead-time process: from the Smith predictor to general multi-input multi-output dead-time compensators. *Frontiers in Control Engineering*, 3, 2022. As equações não abriram, só o texto. https://www.frontiersin.org/articles/10.3389/fcteg.2022.953768
4. Vodenčarević, A.; Osmić, J. Identification and design of the Smith predictor-based process controller with dead time. *Elektrotehniški vestnik*, 87(3), 2020. https://ev.fe.uni-lj.si/3-2020/Vodencarevic.pdf
5. Grimholt, C.; Skogestad, S. Should we forget the Smith predictor? 3rd IFAC Conference on Advances in PID Control, 2018. https://skoge.folk.ntnu.no/prost/proceedings/PID-2018/0130.PDF
6. Ingimundarson, A.; Hägglund, T. Performance comparison between PID and dead-time compensating controllers. *Journal of Process Control*, 12, 887–895, 2002. Lido como o artigo 2 da tese de Ingimundarson, Universidade de Lund, 2003. https://lup.lub.lu.se/search/files/4658982/8571804.pdf
7. Skogestad, S. Simple analytic rules for model reduction and PID controller tuning. *Journal of Process Control*, 13, 291–309, 2003. https://skoge.folk.ntnu.no/publications/2003/tuningPID/finalpaper.pdf
8. Hajdu, D.; Insperger, T. Time domain analysis of the Smith predictor in case of parameter uncertainties: a case study. ASME IDETC/CIE, DETC2013-12324, 2013. https://www.mm.bme.hu/~hajdu/publication/2013_asme_smith.pdf
9. Neacă, A.-M.; Neacă, M.-I. Methods of automatic control applied to a resistive furnace for thermal treatments. *Annals of the University of Craiova, Electrical Engineering series*, 37, 2013. Os parâmetros do modelo estavam ilegíveis na cópia lida, por isso não são citados. https://elth.ucv.ro/fisiere/anale/2013/P15.pdf

**Só a referência, sem acesso ao texto**

1. Smith, O. J. M. Closer control of loops with dead time. *Chemical Engineering Progress*, 53, 217–219, 1957.
