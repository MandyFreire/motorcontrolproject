# PID fixo, tabela de ganhos e fuzzy em um forno acima de 500 °C

**Tudo aqui é simulação.** O forno é um modelo de laboratório com valores escolhidos para o estudo e declarados na seção 3. Não é a medição de um forno real.

## 1. Pergunta e resposta

Nos comentários do post, Marco Antônio contou que o PID falhava acima de 500 °C quando o setpoint mudava, e Luciano lembrou dos ganhos que mudam com o ponto de operação. A pergunta do estudo é se um PID de ganhos fixos dá conta de um forno que perde calor por radiação, e se o fuzzy resolve o que ele não resolve.

**Resposta.** O que faz diferença é o controlador enxergar a temperatura, e não ele ser fuzzy.

| | Critério J da sintonia (menor é melhor) | Acomodação de 500 para 900 °C | Oscilação em regime a 900 °C | Custo no Arduino Uno |
|---|---|---|---|---|
| PID fixo, sintonizado só a frio | não se aplica | 5.151 s | não | 0,15 ms |
| PID fixo, melhor compromisso | 2,15 | 1.790 s | não | 0,15 ms |
| **PID com ganhos por tabela** | **1,41** | **506 s** | não | 0,27 ms |
| Fuzzy olhando só o erro | 3,52 | 674 s | sim, 3,2 °C pico a pico | 0,64 ms |
| Fuzzy olhando o erro e a temperatura | 1,67 | 447 s | não | 0,80 ms |

- O relato do Marco Antônio aparece no modelo. O PID ajustado a frio leva 5.151 s para acomodar em 900 °C, dez vezes a tabela.
- O melhor PID fixo possível neste critério ainda leva 3,5 vezes o tempo da tabela.
- Um fuzzy que escolhe os ganhos **pela temperatura** é a própria tabela, com igualdade matemática (seção 5.3).
- O fuzzy com regras sobre o erro ajuda na recuperação de perturbações, mas sozinho não corrige a mudança do forno e entra em oscilação a quente.

![Respostas dos controladores](respostas.png)

## 2. Modelo do forno

Três corpos trocam calor: a resistência elétrica (Te), a carga (T) e o termopar (Tm). As temperaturas entram em kelvin.

```
Ce·dTe/dt = u·Pmax − σ·Ge·(Te⁴ − T⁴)                                         (1)
C ·dT/dt  = σ·Ge·(Te⁴ − T⁴) − hA·(T − Ta) − σ·Gp·(T⁴ − Ta⁴)                  (2)
τm·dTm/dt = T − Tm                                                            (3)
```

De onde vem cada termo:

- **Balanço de energia por corpo.** O que entra menos o que sai é o que o corpo acumula. Tratar a carga como um corpo de temperatura única exige número de Biot bem menor que 1, e o erro fica em torno de 3 % até Bi ≈ 0,1 [1].
- **Radiação.** A lei de Stefan-Boltzmann dá emissão σT⁴, com σ = 5,670374×10⁻⁸ W/m²K⁴ [1]. A troca líquida entre dois corpos cinzas fica proporcional à diferença das quartas potências. Ge e Gp juntam emissividade, área e fator de forma em um número só, em m².
- **Mesma forma na literatura.** A tese de Roetzer, da TU Wien, sobre fornos de reaquecimento, trata a radiação como o mecanismo dominante dentro da câmara e chega a um modelo reduzido de primeira ordem com termo T⁴ [2].
- **Atuador.** u vai de 0 a 1. O forno não tem resfriamento ativo, então u nunca é negativo e a descida depende só das perdas.

Hipóteses: propriedades constantes, potência proporcional a u, sem tempo morto e sem gradiente dentro da carga.

## 3. Valores usados

| Símbolo | Valor | Origem |
|---|---|---|
| C | 4.500 J/K | 7,5 kg de aço inox × 600 J/kgK. O calor específico do 1.4301 vai de 490 a 660 J/kgK entre a temperatura ambiente e 1.200 °C [3] |
| Ce | 700 J/K | 1 kg de Kanthal A-1 × 700 J/kgK. O catálogo dá de 710 a 750 entre 600 e 1.200 °C [4] |
| Ge | 0,035 m² | escolha: 0,05 m² de resistência × emissividade 0,70 do Kanthal oxidado [4] |
| Gp | 0,048 m² | escolha: área efetiva de perda por radiação |
| hA | 0,6 W/K | escolha: perda por convecção e condução |
| τm | 10 s | escolha: termopar com bainha |
| Pmax | 8.000 W | escolha: folga para manter 900 °C com 71 % da potência |
| Ta | 25 °C | escolha |
| Ts | 1 s | período de amostragem |
| Tf | 10 s | filtro da derivada |

**Duas conferências de coerência**

1. *A resistência aguenta?* No pior caso, potência máxima com a carga a 900 °C (1.173,15 K), Te⁴ = 1.173,15⁴ + 8.000/(σ·0,035) = 1,894×10¹² + 4,031×10¹² = 5,925×10¹² K⁴. Logo Te = 1.560 K = 1.287 °C, abaixo do limite de 1.400 °C do Kanthal A-1 [4].
2. *O corpo único vale?* Para uma chapa de 10 mm com 7,5 kg, a área total das duas faces é cerca de 0,19 m². A 900 °C o coeficiente equivalente é (gT + gL)/área = (12,8 + 18,2)/0,19 = 163 W/m²K. Com meia espessura de 5 mm e condutividade da ordem de 25 W/mK (valor assumido), Bi = 163·0,005/25 = 0,03, abaixo de 0,1.

## 4. O que a radiação faz com a dinâmica

### 4.1 Equilíbrio

Para manter a carga em T, a potência é igual à perda, e Te sai de (1) com dTe/dt = 0:

```
P  = hA·(T − Ta) + σ·Gp·(T⁴ − Ta⁴)
Te = (T⁴ + P/(σ·Ge))^(1/4)
```

### 4.2 Linearização

A linearização jacobiana em torno do equilíbrio [5, seção 6.4] troca cada fluxo pela sua derivada. A derivada de σGT⁴ é 4σGT³, então o "coeficiente" da radiação cresce com o cubo da temperatura:

```
ge = 4σ·Ge·Te³      gT = 4σ·Ge·T³      gL = hA + 4σ·Gp·T³       [W/K]
```

Substituindo em (1) e (2) e passando para Laplace:

```
T(s)/U(s) = Pmax·ge / { Ce·C·s² + [Ce·(gT + gL) + C·ge]·s + ge·gL }
          = k / [(τ1·s + 1)(τ2·s + 1)]

k  = Pmax/gL
a2 = Ce·C/(ge·gL)          a1 = [Ce·(gT + gL) + C·ge]/(ge·gL)
τ1, τ2 = [a1 ± √(a1² − 4·a2)]/2
```

O discriminante nunca é negativo. Multiplicado por (ge·gL)², ele vira [Ce·(gT + gL) − C·ge]² + 4·C·Ce·ge·gT, que é positivo. Por isso os dois polos são reais.

### 4.3 Conta à mão em 550 °C

T = 823,15 K, T³ = 5,5774×10⁸, T⁴ = 4,5911×10¹¹, Ta⁴ = 7,90×10⁹.

```
convecção  0,6·(823,15 − 298,15)                         =   315,0 W
radiação   5,670374e-8·0,048·(4,5911e11 − 0,0790e11)     = 1.228,1 W
P = 1.543,1 W      u = 1.543,1/8.000 = 0,193

Te⁴ = 4,5911e11 + 1.543,1/(5,670374e-8·0,035) = 1,23664e12     Te = 1.054,5 K = 781 °C

ge = 4·1,98463e-9·1.054,5³   = 9,31 W/K
gT = 4·1,98463e-9·5,5774e8   = 4,43 W/K
gL = 0,6 + 4·2,72178e-9·5,5774e8 = 6,67 W/K

k  = 8.000/6,67 = 1.199 K por unidade de u
a2 = 700·4.500/(9,31·6,67)                 = 50.710 s²
a1 = [700·(4,43 + 6,67) + 4.500·9,31]/62,1 = 799,5 s
τ1 = 730,1 s      τ2 = 69,5 s
```

### 4.4 A mesma conta em toda a faixa

| T (°C) | Te (°C) | P (W) | k (K) | τ1 (s) | τ2 (s) | k/τ1 (K/s) | Ku | Tu (s) |
|---|---|---|---|---|---|---|---|---|
| 100 | 217 | 76 | 6.863 | 4.183 | 690 | 1,64 | 0,069 | 495 |
| 300 | 484 | 437 | 3.019 | 1.827 | 189 | 1,65 | 0,067 | 266 |
| 500 | 722 | 1.236 | 1.421 | 864 | 83 | 1,64 | 0,072 | 177 |
| 550 | 781 | 1.543 | 1.199 | 730 | 69 | 1,64 | 0,073 | 162 |
| 700 | 961 | 2.825 | 752 | 459 | 43 | 1,64 | 0,079 | 127 |
| 900 | 1.203 | 5.659 | 440 | 269 | 25 | 1,64 | 0,090 | 97 |

Ku e Tu são o ganho e o período no limite de estabilidade com controle proporcional, incluindo o termopar e meio período de amostragem.

![O que muda com a temperatura](planta.png)

**Leitura.** De 100 para 900 °C o ganho cai 16 vezes, e as constantes de tempo também encurtam 16 e 27 vezes. Só que k e τ1 caem juntos, porque os dois são divididos pela mesma gL:

```
k/τ1 ≈ Pmax/(C + Ce·gT/ge)
```

A velocidade inicial de subida quase não depende da temperatura. Por isso o ganho limite Ku muda só 35 %, enquanto o período Tu muda 5 vezes. **O que precisa mudar com a temperatura são os tempos integral e derivativo, muito mais que o ganho proporcional.**

## 5. Os controladores

Todos usam a mesma lei PID do repositório: derivada na medição com filtro, saturação e integração condicional. Muda apenas quem escolhe os ganhos.

### 5.1 Ponto de partida à mão, regra SIMC

A regra SIMC de Skogestad [6] dá os ganhos direto do modelo. Primeiro reduz-se o modelo pela regra da metade: metade da constante desprezada (o termopar) vai para τ2 e metade para o atraso efetivo, mais meio período de amostragem.

```
τ2' = τ2 + τm/2      θ = τm/2 + Ts/2
Kc = τ1/[k·(τc + θ)]      τI = min(τ1, 4·(τc + θ))      τD = τ2'          (forma série)
Kp = Kc·(1 + τD/τI)       Ki = Kc/τI                    Kd = Kc·τD        (forma paralela)
```

Em 550 °C, com τc = 60 s:

```
τ2' = 69,5 + 5 = 74,5 s        θ = 5 + 0,5 = 5,5 s
Kc = 730,1/(1.199·65,5) = 0,00930      τI = min(730; 262) = 262 s
Kp = 0,0119      Ki = 3,55e-5      Kd = 0,692
```

| T (°C) | Kp | Ki | Kd |
|---|---|---|---|
| 100 | 0,0340 | 3,55×10⁻⁵ | 6,47 |
| 300 | 0,0161 | 3,53×10⁻⁵ | 1,79 |
| 550 | 0,0119 | 3,55×10⁻⁵ | 0,69 |
| 900 | 0,0104 | 3,56×10⁻⁵ | 0,28 |

A regra confirma a leitura da seção 4: com τc fixo, a derivada cai 23 vezes de 100 para 900 °C.

### 5.2 PID com ganhos por tabela

É o *gain scheduling* clássico. As aulas de Bernhardsson e Åström [7] dão quatro passos: escolher uma variável que reflita a mudança da dinâmica, projetar um controlador linear em cada condição, interpolar e verificar em simulação. A revisão de Leith e Leithead [8] descreve o mesmo procedimento e avisa que o projeto por equilíbrios só vale perto deles e com variação lenta. Rugh e Shamma [9] é a outra revisão de referência.

- **Variável:** a temperatura medida.
- **Projeto:** um PID em cada faixa, com pontos em 250, 550 e 850 °C.
- **Interpolação:** linear entre os pontos, com os extremos presos.
- **Verificação:** a tabela montada com os três projetos locais passou do limite de sobressinal na faixa do meio (6,0 % contra 5 %). É o alerta de [8] aparecendo na prática. Por isso a tabela inteira foi refinada depois, no mesmo critério.

A técnica já foi usada em equipamento real. Álvarez de Miguel e colegas [10] controlaram um aquecedor elétrico de ar até cerca de 1.000 °C com 12 controladores PI e PID, trocados pela temperatura e pela vazão. Lá o ganho identificado sobe com a temperatura em parte da faixa, ao contrário daqui, porque a planta é outra. **A tabela é de cada forno.**

### 5.3 Fuzzy na temperatura é a tabela

Um fuzzy Sugeno de ordem zero, com um triângulo por ponto da tabela e regras do tipo "se T é M_i, então Kp = Kp_i", calcula Σμ_i·Kp_i/Σμ_i. Entre dois pontos vizinhos separados por d, só dois triângulos estão ativos:

```
μ_i = 1 − (T − T_i)/d      μ_(i+1) = (T − T_i)/d      μ_i + μ_(i+1) = 1
Kp = Kp_i·(1 − x) + Kp_(i+1)·x,   com x = (T − T_i)/d
```

Essa é a interpolação linear. O `conferir.py` mediu diferença relativa de 2×10⁻¹⁴ em 5.001 temperaturas. Quem compara "fuzzy por temperatura" com "tabela" nessas condições compara a mesma coisa. Outras funções de pertinência só mudam a curva entre os pontos.

### 5.4 Fuzzy no erro

É a proposta de Zhao, Tomizuka e Isaka [11]: 49 regras sobre o erro e a sua variação escolhem os ganhos dentro de uma faixa ligada a Ku e Tu.

```
Kp = Ku·(0,32 + 0,28·Kp')      Kd = Ku·Tu·(0,08 + 0,07·Kd')      Ki = Kp²/(α·Kd)
```

Kp' e Kd' ficam entre 0 e 1, e α entre 2 e 5. Erro grande pede Kp alto e α baixo. Perto da referência a regra troca o equilíbrio entre as parcelas.

**O que não é idêntico ao artigo.** O texto original não estava em acesso aberto. As faixas vieram de [12] e as três tabelas de regras de [13], que descrevem o método. As saídas são valores únicos (0 ou 1) no lugar das curvas logarítmicas das saídas "pequeno" e "grande", e o otimizador escolhe Ku, Tu e as escalas das entradas.

São duas versões:

- **Fuzzy no erro:** um conjunto só de Ku, Tu e escalas para o forno inteiro. Ele não sabe a que temperatura está.
- **Fuzzy no erro e na temperatura:** os quatro parâmetros são interpolados em 250, 550 e 850 °C, como na tabela.

### 5.5 Um cuidado de implementação

Se o integrador guarda ∫e e é multiplicado por Ki depois, trocar o Ki muda a saída de uma vez, sem que nada tenha acontecido no forno. Aqui o integrador guarda ∫Ki·e, já em unidade de potência. Assim a troca do Ki só vale para o erro novo. Bernhardsson e Åström [7] listam essa troca suave de parâmetros como um ponto a tratar, e [8] mostra que a forma de implementar pode anular o ganho do método.

## 6. Critério de sintonia

O mesmo para todos, com o mesmo otimizador (evolução diferencial) e a mesma semente:

```
J = média(IAE/IAE_mín) + 10·média(max(0, sobressinal% − 5)²) + 10·média|Δu|
```

- **Degraus:** 200→300, 500→600 e 800→900 °C, sem ruído, 2.500 s cada.
- **Esforço:** patamares em 300, 600 e 900 °C com ruído de 0,5 °C no termopar. |Δu| é a variação média de potência por amostra.
- **Forma do critério:** segue a do `motorlib/tuning.py`, com erro, limite de 5 % de sobressinal e penalidade de esforço. Aqui o erro é o IAE dividido pelo mínimo físico, para uma faixa lenta não pesar mais que uma rápida.
- **Repetição:** uma segunda semente chegou a J com diferença de até 0,4 %.

### 6.1 IAE mínimo

Potência máxima até a carga chegar à referência, e erro zero depois. Nenhum controlador faz menos numa subida: no modelo, mais potência nunca deixa nenhum corpo mais frio, então a curva de potência máxima fica por cima de todas as outras. O IAE relativo é sempre maior ou igual a 1.

### 6.2 IAE, ISE e ITAE

IAE = ∫|e|dt, ISE = ∫e²dt e ITAE = ∫t·|e|dt. O relatório de Graham e Lathrop [14] compara os três e considera o ITAE o mais seletivo, o IAE moderado e o ISE pouco seletivo. Aqui isso aparece: de 500 para 900 °C, o PID fixo tem ISE só 2 % maior que o da tabela, IAE 34 % maior e ITAE 4,6 vezes maior. O ISE quase não vê a cauda lenta.

### 6.3 Resultado da sintonia

| Controlador | Parâmetros livres | J | IAE/mín 200→300 | 500→600 | 800→900 | Δu médio (frio, meio, quente) |
|---|---|---|---|---|---|---|
| PID fixo | 3 | 2,153 | 1,52 | 1,37 | 1,97 | 4,9 / 5,5 / 5,5 % |
| PID por tabela | 9 | 1,409 | 1,30 | 1,18 | 1,06 | 4,4 / 2,0 / 0,5 % |
| Fuzzy no erro | 4 | 3,521 | 1,31 | 1,65 | 1,75 | 9,2 / 23,3 / 23,9 % |
| Fuzzy no erro e na temperatura | 12 | 1,674 | 1,31 | 1,11 | 1,06 | 8,4 / 4,8 / 2,2 % |

Ganhos do PID: fixo com Kp = 0,0166, Ki = 1,45×10⁻⁵ e Kd = 0,856. Tabela em 250, 550 e 850 °C com Kp = 0,0158, 0,0128 e 0,0094, Ki = 4,84×10⁻⁶, 2,48×10⁻⁵ e 7,49×10⁻⁵, e Kd = 0,818, 0,282 e 0,001. O Kp muda 1,7 vez e o Ki, 15 vezes.

A tabela tem mais parâmetros livres, e essa é a vantagem que ela traz. O teste justo é o da seção 7, em situações que não entraram na sintonia.

## 7. Testes fora da sintonia

Tabelas completas em [`resultados/resumo.md`](resultados/resumo.md).

**Acomodação em ±2 % do degrau (s)**

| Controlador | 150→250 | 350→450 | 650→750 | 500→900 | 900→600 |
|---|---|---|---|---|---|
| PID sintonizado a frio | 723 | 295 | 4.159 | 5.151 | 5.507 |
| PID sintonizado a quente | 5.912 | 4.637 | 490 | 495 | 859 |
| PID fixo | 1.274 | 243 | 592 | 1.790 | 2.020 |
| PID por tabela | 733 | 369 | 309 | 506 | 909 |
| Fuzzy no erro | 826 | 635 | 862 | 674 | 671 |
| Fuzzy no erro e na temperatura | 816 | 398 | 249 | 447 | 594 |

- O PID sintonizado a quente falha do outro jeito: a frio ele passa 81 % do ponto no degrau 150→250.
- Na descida de 500 para 400 °C a tabela não ajuda (1.202 s contra 1.100 s do PID fixo). Sem resfriamento, quem manda é a perda de calor.
- Fora da faixa de sintonia, em 150→250 °C, todos passam do limite de 5 % de sobressinal (9,6 a 12,4 % nos cinco melhores).

**Porta entreaberta, perda 30 % maior**

| Controlador | Maior desvio a 900 °C | IAE a 300 °C | IAE a 600 °C | IAE a 900 °C |
|---|---|---|---|---|
| PID fixo | 9,7 °C | 1.127 | 4.901 | 14.497 |
| PID por tabela | 17,1 °C | 1.943 | 2.195 | 2.832 |
| Fuzzy no erro | 5,8 °C | 64 | 300 | 3.251 |
| Fuzzy no erro e na temperatura | 11,6 °C | 98 | 455 | 1.285 |

Aqui a tabela **não** ganha em tudo. Ela cai mais que o PID fixo no primeiro momento, porque ficou quase sem derivada a quente, e recupera muito mais rápido (310 s contra 3.144 s para voltar a ±1 °C). A 300 °C o PID fixo é melhor que ela. O fuzzy com temperatura é o melhor a 900 °C no IAE. Perturbação não entrou no critério de sintonia, e incluir mudaria os ganhos.

**O fuzzy no erro oscila a quente.** Sem ruído nenhum, nos últimos 1.000 s do degrau 800→900 °C, a temperatura varia 3,2 °C de pico a pico e a potência varia 68 pontos percentuais, sem amortecer. Os números bons dele na porta vêm de um ganho alto demais para o forno quente. Medido por `estabilidade.py`.

**200 fornos diferentes.** C, Ce, Ge, Gp, hA e τm sorteados em ±25 %, com ruído, e os ganhos do forno nominal.

| Controlador | Sobressinal acima de 10 %, 200→300 | 500→600 | 800→900 |
|---|---|---|---|
| PID fixo | 62 de 200 | 0 | 0 |
| PID por tabela | 52 | 6 | 1 |
| Fuzzy no erro | 63 | 0 | 0 |
| Fuzzy no erro e na temperatura | 65 | 20 | 3 |

A vantagem da tabela continua com o forno errado. O IAE mediano dela é menor que o do PID fixo nas três faixas, com 12.913 contra 15.948, 9.155 contra 10.739 e 11.016 contra 19.649. Em troca, ela é menos conservadora no meio e no quente. A frio, um quarto ou mais dos fornos passa de 10 % com qualquer um dos quatro.

## 8. A conclusão depende das escolhas do estudo?

**Peso do esforço.** Toda a sintonia foi refeita com peso 3 e 30, no lugar de 10.

| Peso | PID fixo | PID por tabela | Fuzzy no erro | Fuzzy no erro e na temperatura |
|---|---|---|---|---|
| 3 | 1,73 | 1,22 | 2,19 | 1,30 |
| 10 | 2,15 | 1,41 | 3,52 | 1,67 |
| 30 | 3,19 | 1,76 | 7,05 | 2,66 |

A ordem não muda. Os valores de J só se comparam dentro da mesma linha.

**Qual parte da radiação importa?** A radiação entra em dois lugares, na perda para fora e na troca entre resistência e carga. Cada uma foi trocada por uma versão linear, igual em inclinação em 550 °C, com nova sintonia.

| Forno | J do PID fixo | J da tabela | Diferença |
|---|---|---|---|
| Os dois efeitos não lineares | 2,15 | 1,41 | 0,74 |
| Só a perda não linear | 1,84 | 1,37 | 0,47 |
| Só a troca com a resistência não linear | 1,41 | 1,26 | 0,15 |
| Tudo linear | 1,42 | 1,30 | 0,12 |

A perda por radiação explica a maior parte, e a troca com a resistência aumenta o problema quando se soma a ela. No forno linear, a tabela quase não compensa. O que sobra de diferença nele vem da saturação e dos parâmetros a mais.

## 9. Passo a passo para auditoria

Dependências no `requirements.txt` da raiz. Os comandos rodam dentro desta pasta.

| Passo | Comando | O que conferir | Tempo em 4 núcleos |
|---|---|---|---|
| 1 | leia a seção 4.3 com uma calculadora | k = 1.199, τ1 = 730 s, τ2 = 69,5 s | 10 min |
| 2 | `python conferir.py` | termina em "Tudo conferido." | menos de 1 min |
| 3 | `python sintonia.py` | refaz `resultados/ganhos.json`, com J igual ao da seção 6.3 | 3 min |
| 4 | `python comparar.py` | refaz os CSVs e o `resumo.md` da seção 7 | 1 a 2 min |
| 5 | `python estabilidade.py` | oscilação de 3,15 °C do fuzzy no erro a 900 °C | menos de 1 min |
| 6 | `python sensibilidade.py ablacao` e `python sensibilidade.py peso` | tabelas da seção 8 | 4 a 6 min cada |
| 7 | `python figura.py` | as duas figuras | segundos |
| 8 | comandos no topo de `custo_uno/medir.c` | custo no Arduino Uno | 1 min |

A última casa decimal pode variar entre computadores.

**O que o `conferir.py` refaz por outro caminho**

| Nº | Verificação | Segundo caminho | Diferença encontrada |
|---|---|---|---|
| 1 | equilíbrio | substituir nas equações (1) a (3) | 4×10⁻¹⁵ K/s |
| 2 | τ1, τ2 e k | autovalores do jacobiano por diferenças finitas, e dois equilíbrios vizinhos | 4×10⁻¹¹ |
| 3 | Ku e Tu | raiz de 1 + Ku·G(jω) | 7×10⁻¹⁶ |
| 4 | SIMC | fórmulas da seção 5.1 reescritas | 0 |
| 5 | fuzzy na temperatura = tabela | 5.001 temperaturas | 2×10⁻¹⁴ |
| 6 | simulação | equações e PID reescritos, integrador DOP853 com tolerância 10⁻¹⁰ | 0,00003 °C |
| 7 | balanço de energia | energia que entrou menos a que saiu | 1×10⁻¹⁵ |
| 8 | IAE mínimo | outro integrador, e nenhum ensaio abaixo dele | 0,02 % |
| 9 | número do CSV | IAE de 500→900 °C refeito | 4×10⁻⁷ |
| 10 | código C do Arduino | 4.000 pontos contra o Python | 3×10⁻⁵ |

**De onde sai cada número do texto**

| Número | Arquivo |
|---|---|
| ganhos e J (6.3) | `resultados/ganhos.json` |
| degraus (7) | `resultados/degraus.csv` |
| porta e potência (7) | `resultados/perturbacoes.csv` |
| 200 fornos (7) | `resultados/fornos.csv` |
| oscilação (7) | `resultados/regime.csv` |
| peso e ablação (8) | `resultados/sens_peso.json` e `sens_ablacao.json` |

**Custo no Arduino Uno.** Ciclos médios do ATmega328P a 16 MHz no simulador simavr 1.6, compilado com avr-gcc 7.3.0 e `-Os`: PID fixo 2.456, tabela 4.344, fuzzy no erro 10.190 e fuzzy no erro e na temperatura 12.743. Dividindo por 16.000, dá 0,15, 0,27, 0,64 e 0,80 ms. Com amostragem de 1 s, todos usam menos de 0,1 % do tempo. **Neste forno o custo de cálculo não decide nada.**

## 10. Limites

- É um forno simulado, com perdas e áreas escolhidas. A ordem entre os controladores pode mudar em outro forno.
- Não há tempo morto. Um forno industrial tem, e isso reduz o ganho possível de todos. É o próximo estudo.
- O calor específico foi tratado como constante. Em aço carbono ele tem um pico perto de 740 °C [15], que não está aqui.
- Só uma receita de fuzzy no erro foi testada. Um fuzzy desenhado de outro jeito pode ir melhor, então o resultado não vale para "o fuzzy" em geral.
- A estabilidade foi verificada por simulação. Não há prova para o sistema com ganhos variáveis.
- **Um caminho que não deu certo.** A primeira tabela usava a regra SIMC com um τc único para todas as temperaturas e dois multiplicadores. Ela ficou com J de 3,99, pior que o PID fixo. Por isso a tabela passou a ter um projeto próprio em cada faixa, que é o procedimento de [7].

## 11. Fontes

A lista separa o que foi consultado no texto do que só tem referência e resumo conferidos.

**Consultadas no texto, nas partes usadas aqui**

1. Lienhard IV, J. H.; Lienhard V, J. H. *A Heat Transfer Textbook*, 5ª ed., v. 5.10, 2020. Seção 1.3. https://ahtt.mit.edu
2. Roetzer, F. *Modeling and control of reheating strategies for refractory metals*. TU Wien, 2021. Seções 3.1.1 e 4.2.3. https://repositum.tuwien.at/bitstream/20.500.12708/18384/1/Roetzer%20Florian%20-%202021%20-%20Modeling%20and%20control%20of%20reheating%20strategies%20for...pdf
3. NETZSCH. *Thermal characterization of 1.4301 stainless steel: determination of the specific heat capacity*. Nota de aplicação. https://analyzing-testing.netzsch.com/en/application-literature/thermal-characterization-of-1-4301-stainless-steel-determination-of-the-specific-heat-capacity
4. Kanthal. *Kanthal A-1, material datasheet*. https://kanthal.com/en/products/material-datasheets/wire/resistance-heating-wire-and-resistance-wire/kanthal-a-1
5. Åström, K. J.; Murray, R. M. *Feedback Systems*, 2ª ed., Princeton University Press. Versão pública de 24/07/2020. Seções 6.4 (linearização) e 8.5 (ganhos variáveis). https://www.cds.caltech.edu/~murray/amwiki/Second_Edition.html
6. Skogestad, S. Simple analytic rules for model reduction and PID controller tuning. *Journal of Process Control*, 13, 291–309, 2003. https://skoge.folk.ntnu.no/publications/2003/tuningPID/finalpaper.pdf
7. Bernhardsson, B.; Åström, K. J. *Gain scheduling*. Aula da Universidade de Lund, 2016. https://control.lth.se/fileadmin/control/Education/DoctorateProgram/ControlSystemsSynthesis/2016/gainscheduling.pdf
8. Leith, D. J.; Leithead, W. E. Survey of gain-scheduling analysis and design. *International Journal of Control*, 2000. Consultado em parte, sem o final. https://mural.maynoothuniversity.ie/id/eprint/1834/
10. Álvarez de Miguel, S. e colegas. Identification model and PI and PID controller design for a novel electric air heater. *Automatika*, 58(1), 55–68, 2017. https://hrcak.srce.hr/file/299297
12. Design of vector control strategies based on fuzzy gain scheduling PID controllers for a grid-connected wind energy conversion system. *Electronics*, 12(6), 1419, 2023. Usado só para as faixas de Kp e Kd. https://www.mdpi.com/2079-9292/12/6/1419
13. Ferdiansyah, I.; Purwanto, E.; Windarko, N. A. Fuzzy gain scheduling of PID (FGS-PID) for speed control three phase induction motor. *EMITTER*, 4(2), 2016. Usado para as três tabelas de regras, que ele atribui a Bousserhane e colegas. https://emitter.pens.ac.id/index.php/emitter/article/download/147/62/0
14. Graham, F. D.; Lathrop, R. C. *Synthesis of "optimum" transient response: criteria and standard forms*. WADC Technical Report 53-66, 1953. https://apps.dtic.mil/sti/tr/pdf/AD0021966.pdf
15. Ala-Outinen, T. *Fire resistance of austenitic stainless steels Polarit 725 and Polarit 761*. VTT Research Notes 1760, 1996. Seção 2.2. https://sarjaweb.vtt.fi/pdf/tiedotteet/1996/T1760.pdf

**Só a referência e o resumo, sem acesso ao texto**

9. Rugh, W. J.; Shamma, J. S. Research on gain scheduling. *Automatica*, 36(10), 1401–1425, 2000.
11. Zhao, Z.-Y.; Tomizuka, M.; Isaka, S. Fuzzy gain scheduling of PID controllers. *IEEE Transactions on Systems, Man, and Cybernetics*, 23(5), 1392–1398, 1993.
