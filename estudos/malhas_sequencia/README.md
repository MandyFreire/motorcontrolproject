# Malhas em sequência

Oito motores iguais em sequência, com um distúrbio de carga só no primeiro. A pergunta veio do comentário do Rafael Nammur no post. Num processo contínuo, cada malha pode amplificar o distúrbio que recebe da anterior. Não é controle em cascata, com malha interna e externa.

Tudo é simulação, no modelo didático CTMS, com os ganhos e pesos de `results/ctms`.

## Resultado

Maior desvio de velocidade depois de um degrau de carga de 5 % do torque de partida, sem ruído, com cada motor seguindo a velocidade medida do anterior.

| Controlador | Malha 1 | Malha 2 | Malha 4 | Malha 8 |
|---|---|---|---|---|
| PID do post | 5,5 % | 3,5 % | 2,4 % | 1,7 % |
| Rede neural | 5,5 % | 3,5 % | 2,4 % | 1,7 % |
| Fuzzy PI do post | 4,9 % | 3,8 % | 4,0 % | 6,3 % |
| PID com Kp e Ki x 1,85 | 4,9 % | 3,6 % | 2,9 % | 2,4 % |
| Fuzzy PI com Ke x 0,57 | 4,9 % | 3,5 % | 2,9 % | 2,5 % |

![Oito motores em sequência](malhas.png)

- O Fuzzy protege melhor a primeira malha, mas já perde para o PID na segunda, e o desvio volta a crescer da terceira em diante.
- A rede neural repete o PID também na sequência.
- O que decide é quanto cada malha repassa. O PID do post nunca repassa mais do que recebe. O Fuzzy do post repassa até 24 % a mais, perto de 0,65 Hz.
- Sem ruído, a causa é a sintonia, não o tipo de controlador. Reduzindo só o Ke do Fuzzy, para ele ter o mesmo tempo integral do PID, o crescimento praticamente some.
- Trocar o jeito de ligar as malhas (o torque de defesa de um motor vira carga do próximo) dá o mesmo quadro. O Fuzzy termina em 7,3 % e o PID em 1,7 %.
- PRBS e soma de senoides também dão o mesmo quadro.

## Com ruído de medição

Ruído do post (1,25 % da referência), dez sementes, média do maior desvio na malha 8.

| Controlador | Degrau de carga | Só ruído, sem carga |
|---|---|---|
| PID do post | 1,8 % | 0,6 % |
| PID com Kp e Ki x 1,85 | 2,3 % | 1,0 % |
| Fuzzy PI do post | 13,7 % | 13,5 % |
| Fuzzy PI com Ke x 0,57 | 12,0 % | 12,1 % |

Valores para malhas ligadas pela velocidade. Ligadas pelo torque, os dois Fuzzy ficam perto de 5 %.
Aqui o ajuste do Ke não resolve, porque o próprio ruído cresce de uma malha para a outra no Fuzzy. A explicação provável, não testada, é que o ruído satura a entrada de variação do erro.

## Limites

- Oito motores iguais, no mesmo modelo usado na sintonia. Uma linha real tem malhas diferentes entre si e tempo morto, que não entraram aqui.
- Pela teoria linear, com um parâmetro do motor 20 % a 50 % fora do modelo (ou J dobrado), o pior caso do PID repassa 1,6 % a mais por malha.
- O PID com Kp e Ki x 1,85 foi ajustado para ter a mesma queda do Fuzzy na primeira malha. O Fuzzy com Ke menor foi ajustado pelo tempo integral. Nenhum dos dois passou pelo otimizador do projeto.

## Reproduzir

    python estudos/malhas_sequencia/malhas.py
    python estudos/malhas_sequencia/conferir.py
    python estudos/malhas_sequencia/robustez.py
    python estudos/malhas_sequencia/figura.py

`conferir.py` calcula o repasse do PID pela função de transferência, sem usar o simulador. A maior diferença para a simulação foi 0,0006.
