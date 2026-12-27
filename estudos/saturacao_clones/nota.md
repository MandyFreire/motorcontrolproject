# Quando um clone neural do PID parece melhor por causa de uma amostra

27 de dez. de 2026 · Amanda Freire

## Resumo

Redes neurais treinadas para copiar um PID podem ter erro muito pequeno e ainda assim responder de forma visivelmente diferente em malha fechada. Em um motor DC simulado, 23 de 100 redes idênticas, com sementes diferentes, zeraram o sobressinal e acomodaram em 1,04 s, contra 0,12 % e 0,98 s do PID. A diferença vem de uma única amostra em que a rede pede mais de 12 V e o anti-windup congela o integrador. Trocar apenas os instantes de congelamento entre a rede e o PID elimina ou reproduz o efeito. O efeito apareceu em 23 de 40 motores e quase desaparece com ruído de medição. A solução testada combina duas mudanças simples, usar back-calculation no PID e na rede e treinar com partidas do repouso até acima da referência de uso. Ela zerou os saltos em 80 motores, dentro da faixa treinada. Com um MPC como professor o efeito é muito maior, com saltos em 377 de 400 redes, e a solução do PID não serve. O que funcionou melhor foi trocar o integrador por um observador de carga. Nos três professores testados, a rede não mostrou vantagem clara sobre uma regressão linear.

## Problema

É comum avaliar um clone por duas medidas, o erro de validação e o desempenho em malha fechada. Quando elas discordam, a explicação costuma ficar em aberto. O PID é um bom caso de estudo porque é linear e conhecido, então cada causa pode ser desligada separadamente.

## Método

- **Planta:** modelo de velocidade de motor DC da Universidade de Michigan, amostrado a 100 Hz, com limite de ±12 V.
- **Professor:** PID com derivada filtrada, sintonizado por otimização. Kp = 13,40, Ki = 27,42 e Kd = 3,1 × 10⁻⁵.
- **Anti-windup:** integração condicional. O integrador congela quando a tensão pedida passa do limite e o erro empurra no mesmo sentido.
- **Clone:** rede 3-8-1 com ReLU, 41 parâmetros, treinada em 20 episódios do PID, com validação por episódio. As entradas são o erro, a integral e a derivada filtrada.
- **Medida de diferença:** distância RMS entre a velocidade com a rede e a velocidade com o PID, em % da referência. Chamamos de salto uma distância acima de 0,1 %.
- **Teste causal:** gravar em quais amostras o integrador congela em uma simulação e impor essa sequência na outra, sem mudar mais nada.

## Resultados

### Uma amostra separa os dois grupos

O PID pede no máximo 11,9996 V. Na rede da figura, que tem erro de validação de só 0,00016 V, o pedido chega a 12,0003 V e o integrador congela uma vez.

![À esquerda, a tensão pedida pela rede passa de 12 V por uma amostra e o PID não. À direita, a rede responde mais devagar, e volta a coincidir com o PID quando usa os congelamentos dele.](figura1.png)

| Grupo | Redes | Erro de validação (mediana) | Sobressinal | Acomodação |
| --- | --- | --- | --- | --- |
| Integrador não congelou | 77 | 0,0008 V | 0,11 a 0,13 % | 0,98 s |
| Integrador congelou uma vez | 23 | 0,0011 V | 0 % | 1,04 s |

O erro de validação quase não prevê a distância até o PID, com correlação de Spearman de 0,21. O próprio PID salta do mesmo jeito quando o Kp aumenta 0,01 %.

**A métrica escolhida decide o vencedor.** Pelo sobressinal, as 23 redes que saltaram parecem melhores que o PID. Pelo ITAE, as mesmas 23 são piores.

### O congelamento é a causa

| Condição | Redes com salto | Maior distância |
| --- | --- | --- |
| Rede com o anti-windup original | 23 de 100 | 0,29 % |
| Rede com os congelamentos do PID | 0 de 100 | 0,03 % |
| PID com os congelamentos de cada rede | 23 de 100, as mesmas | 0,29 % |
| Rede sem anti-windup | 0 de 100 | 0,03 % |

### Depende da folga até a saturação

Foram testados 40 motores, o original e 39 com parâmetros sorteados. O PID foi sintonizado de novo em cada um, com 40 redes por motor.

| Pico de tensão pedido pelo PID | Motores com salto | Redes com salto |
| --- | --- | --- |
| Mais de 0,25 V abaixo do limite | 0 de 16 | 0 de 640 |
| A até 0,05 V do limite | 15 de 15 | 102 de 600 |
| Mais de 0,05 V acima do limite | 8 de 9 | 122 de 360 |

Impor os congelamentos do PID eliminou os 224 saltos. O salto também apareceu com 4 a 32 neurônios, em ReLU e em tanh.

### O ruído quase apaga o efeito

| Ruído de medição (% da referência) | Casos com salto |
| --- | --- |
| 0 | 23 % |
| 0,01 | 19 % |
| 0,1 | 2,6 % |
| 1,25 | 0 % |

Nos 40 motores, com ruído de 1,25 %, sobraram 3 saltos em 1.600 redes.

## Recomendações

Quem compara um clone com o professor em simulação sem ruído deve:

1. relatar a folga entre o pico de tensão pedido e o limite;
2. contar em quantas amostras o congelamento da rede difere do congelamento do professor;
3. repetir a comparação com várias sementes e com ruído realista;
4. mostrar mais de uma métrica, porque o sobressinal e o ITAE podem apontar vencedores opostos.

## Solução

**Trocar a integração condicional por back-calculation, no PID e na rede, e ampliar os dados de treino.** A integração condicional liga e desliga, então um erro minúsculo muda o integrador de uma vez. O back-calculation corrige o integrador na proporção do excesso de tensão, então um erro minúsculo causa uma correção minúscula. Os dados extras são 8 episódios que partem do repouso, com referência de 1,0 a 1,3 vez a original.

Cada solução foi testada com 40 redes em cada um de 80 motores. A escolha foi feita nos 40 primeiros, e os outros 40 serviram só para confirmar. A tabela soma os dois grupos, com 3.200 redes por coluna.

| Solução | Saltos na referência original | Saltos com referência 10 % maior | Saltos com referência 20 % maior |
| --- | --- | --- | --- |
| Como está hoje | 573 | 28 | 68 |
| Só mais dados de treino | 530 | 6 | 17 |
| Só back-calculation | 0 | 11 | 99 |
| PID com 0,25 V de folga | 0 | 75 | 76 |
| **Back-calculation e mais dados** | **0** | **0** | **0** |
| Regressão linear no lugar da rede | 0 | 0 | 0 |

A combinação também não teve saltos com degrau de carga nem com ruído de 0,1 %. O resultado foi o mesmo nos 40 motores de confirmação.

### O que cada resultado ensina

- **Se o professor é um PID, a regressão linear basta.** Ela copia o PID com erro praticamente zero e não salta. O caso de um professor que não é linear está na seção do MPC.
- **Deixar folga só funciona na referência usada na sintonia.** Com referência maior, o PID volta a encostar no limite. O ITAE também piorou, 4 % na mediana e até 50 %.
- **As duas mudanças são necessárias.** O back-calculation remove a troca brusca. Os dados extras evitam que a rede trabalhe fora do que viu no treino.
- **É preciso mudar o PID também.** Testamos um anti-windup diferente só na rede, e os saltos aumentaram.
- **Duas outras tentativas ficaram atrás.** Integrar só a parte do passo que cabe até o limite, com os mesmos dados extras, deixou 5 saltos com referência 20 % maior. Repetir no treino as amostras perto de 12 V deixou 505 saltos na referência original.

### Custos e limites da solução

- **O PID muda de comportamento.** Na referência original, o ITAE do PID ficou igual na mediana, mas piorou mais de 5 % em 18 dos 80 motores, até 24 %. Com referência 20 % maior, melhorou 20 % na mediana. O PID não foi sintonizado de novo depois da troca.
- **O ajuste do back-calculation não foi crítico.** Em 10 motores, constantes de 0,1 a 2 s deram zero saltos até a referência 20 % maior.
- **Fora da faixa treinada o problema volta.** Com referência 30 % maior, na borda dos dados, foram de 15 a 22 saltos em 400 redes. Com 40 %, de 72 a 130.

## Teste com um MPC como professor

O MPC calcula a melhor sequência de tensões para os próximos 0,2 s, respeitando o limite de ±12 V. Ele soma o erro em um integrador, que congela quando a tensão chega ao limite. Foram 20 motores, com 20 redes de 16 neurônios por variante.

### O salto fica muito mais comum

O PID só passa perto de 12 V, mas o MPC trabalha exatamente em 12 V durante boa parte da subida. A cópia erra um pouco para mais ou para menos em cada amostra, e cada erro muda a decisão de congelar. Saltaram 377 de 400 redes, em todos os 20 motores. Em 10 motores, ao menos uma rede se afastou mais de 10 % da referência, e a pior se afastou 228 %, ou seja, perdeu o controle do motor.

A causa é a mesma do PID. Com os congelamentos do MPC, nenhuma rede saltou. Com os congelamentos de cada rede, o MPC saltou exatamente nos mesmos casos.

![À esquerda, no motor original, a rede com distância mediana passa da referência mais que o MPC. À direita, saltam 94 % dos clones com a trava em 12 V, 93 % com mais dados, 0,25 % com a trava a 0,05 V do limite e nenhum com observador ou regressão linear.](figura2.png)

### A solução do PID não serve para o MPC

O back-calculation corrige o integrador pelo excesso de tensão. A saída do MPC nunca passa do limite, então o excesso é sempre zero e o integrador acumula sem freio. As cópias ficam fiéis, mas a um professor ruim, com sobressinal de 33 %.

| Variante, no MPC e na rede | Saltos na referência original | Saltos com referência 10 % maior | Saltos com referência 20 % maior | Sobressinal do MPC |
| --- | --- | --- | --- | --- |
| Congelar em 12 V | 377 | 387 | 380 | 1,6 % |
| Congelar em 12 V e mais dados | 371 | 388 | 384 | 1,6 % |
| Back-calculation pela saída e mais dados | 0 | 4 | 8 | 33 % |
| Back-calculation pela lei sem limite e mais dados | 0 | 0 | 0 | 6,4 % |
| Congelar a 0,05 V do limite e mais dados | 1 | 1 | 0 | 1,6 % |
| **Observador de carga e mais dados** | **0** | **0** | **0** | **0,6 %** |
| Regressão linear, congelando em 12 V | 0 | 0 | 0 | 1,6 % |

São 400 redes por coluna, e o sobressinal é a mediana dos 20 motores na referência original.

- **O observador de carga foi a melhor opção.** Ele estima o torque de carga a partir da tensão realmente aplicada, então não há integrador para congelar. O ITAE do MPC também melhorou, 11 % na mediana.
- **Congelar um pouco antes do limite é a mudança mais simples.** A margem de 0,05 V precisa ser maior que o erro da rede. Sobrou um salto em 400.

### A rede ainda não se justificou

Neste motor, o MPC só com limite de tensão é igual a um controlador linear (LQR) cortado em 12 V, com diferença máxima de 0,00001 V. Por isso a regressão linear o copia com erro praticamente zero.

Testamos então um MPC que também limita a variação da tensão a 0,5 V por amostra. No motor original, ele se afasta até 1 V do LQR cortado, então a lei deixa de ser linear. Foram 5 motores, com 20 redes de 32 neurônios em cada.

| Cópia do MPC com limite de variação | Acima de 0,1 % de distância | Maior distância |
| --- | --- | --- |
| Rede, congelando no limite | 100 de 100 | 235 % |
| Rede, congelando a 0,05 V do limite | 82 de 100 | 219 % |
| Rede, com observador de carga | 53 de 100 | 0,6 % |
| Regressão linear, com observador de carga | 21 de 100 | 0,12 % |

O observador de novo evitou a perda de controle. As distâncias que sobraram com ele são pequenas e vêm do erro da própria cópia, porque não há congelamento. Mesmo com um professor não linear, a rede não mostrou vantagem clara. A regressão linear cortada nos limites foi melhor na referência original, 21 contra 53, e a rede foi melhor com degrau de carga, 53 contra 66.

## Relação com trabalhos anteriores

Que uma cópia precisa não garante o mesmo comportamento em malha fechada já é conhecido. A [revisão de Madrigal e colegas (2026)](https://arxiv.org/abs/2612.32695) organiza esse tema e traz um exemplo com PID, analisado por margem de robustez local. Ela também observa que, quando o professor está exatamente no limite de atuação, um erro arbitrariamente pequeno já viola a restrição. O texto não trata de anti-windup nem do congelamento do integrador.

[Bencherifi e colegas (2026)](https://www.mdpi.com/2076-0825/15/11/592) mostram, em um motor de indução simulado, que o erro de validação não ordena os clones. Eles citam a saturação e a ação integral como explicações possíveis, sem testar cada uma.

As peças da solução também são conhecidas. Estimar a perturbação para eliminar o erro de regime é prática comum em MPC, descrita no tutorial de Pannocchia. O back-calculation é um anti-windup clássico, e já existe [PID com anti-windup treinado por reforço](https://arxiv.org/pdf/2005.04539). Levar o integrador até o limite, em vez de congelar, aparece no [PID de estrutura variável de Hall, Hodel e Hung](https://ntrs.nasa.gov/api/citations/19990041955/downloads/19990041955.pdf). Ampliar os dados para cobrir os estados visitados é a preocupação central da clonagem de comportamento.

A contribuição desta nota é mais estreita. Ela mostra, por intervenção direta, que o congelamento do integrador explica os saltos neste caso, mede quando isso acontece e testa qual combinação de técnicas conhecidas os elimina. Nas buscas feitas na web aberta até 27/12/2026 não encontramos outro trabalho que isole esse mecanismo em clones neurais.

## Limitações

- Tudo é simulação, com um modelo linear de motor. Não houve ensaio em bancada.
- No PID, o efeito é pequeno, com distância RMS de até 0,34 % da referência. No MPC ele chega à perda de controle, mas só em simulação.
- O limiar de 0,1 % para chamar de salto foi escolhido por nós.
- A busca não incluiu IEEE Xplore nem Scopus. Três trabalhos do grupo de Madrigal sobre clones de PID, citados na revisão, não estavam abertos para leitura completa.
- O MPC foi testado com um único conjunto de pesos e com o modelo exato do motor. O observador usa esse mesmo modelo, e não testamos erro de modelo nem execução em microcontrolador. O MPC com limite de variação foi testado em só 5 motores.

## Código e dados

Os scripts e os resultados de todas as sementes estão na pasta `estudos/saturacao_clones`. O modelo, o PID e a receita de treino vêm do mesmo repositório, [motorcontrolproject](https://github.com/MandyFreire/motorcontrolproject).

## Referências

- Bencherifi, S. e colegas. [Supervised Learning Accuracy Versus Closed-Loop Control Performance in Neural Behavioral Cloning of an Integral Sliding-Mode Controller for an Induction Motor Drive](https://www.mdpi.com/2076-0825/15/11/592). Actuators 15(11), 592, 2026.
- Madrigal, S.; Visioli, A.; Arrieta, O.; Vilanova, R. [When Neural Networks Replace Controllers: A Review of Inherited Properties and Closed-Loop Guarantees](https://arxiv.org/abs/2612.32695). arXiv 2612.32695, 2026.
- Pannocchia, G. [Offset-free tracking MPC: A tutorial review and comparison of different formulations](https://arpi.unipi.it/bitstream/11568/759798/1/paper.pdf).
