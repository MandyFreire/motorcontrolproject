# Comece aqui

Primeira vez por aqui? Calma, você não precisa entender o projeto inteiro para ver ele funcionando. São três níveis. Os dois primeiros não precisam de motor nem de Arduino.

| Nível | Tempo | Precisa de | O que você vê |
|---|---|---|---|
| 1. Rodar a disputa | 10 min | Só Python | PID, Fuzzy PI e rede neural no mesmo motor simulado |
| 2. Mexer no PID | 5 min | O mesmo do nível 1 | O que acontece quando você troca os ganhos |
| 3. Ir para a bancada | Um fim de semana | Arduino Uno, motor com encoder e driver | Os mesmos controladores em um motor de verdade |

**Quem são os três**

| Controlador | Em uma frase |
|---|---|
| PID | Corrige pelo erro de agora, pelo acumulado e pela tendência |
| Fuzzy PI | Usa regras do tipo "se o erro é grande e está caindo, alivie" |
| Rede neural (MLP) | Aprendeu copiando o PID |

## Nível 1. Rodar a disputa

1. Instale o Python 3.12 ou mais novo em [python.org](https://www.python.org/downloads/). No Windows, marque a opção "Add python.exe to PATH" na instalação. Os resultados publicados foram gerados com o 3.13.
2. Baixe o projeto. Quem usa Git faz `git clone https://github.com/MandyFreire/motorcontrolproject.git`. Quem não usa clica em **Code** e depois em **Download ZIP** aqui no GitHub, e descompacta.
3. Abra um terminal dentro da pasta do projeto e crie um ambiente só para ele, para não bagunçar o Python do computador:

   Windows (PowerShell)
   ```
   py -m venv .venv
   .venv\Scripts\activate
   ```

   Mac ou Linux
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Instale as bibliotecas e rode:
   ```
   pip install -r requirements.txt
   python run_all.py
   ```

Leva menos de um minuto depois da instalação.

**Agora abra `results/ctms/resposta_cenarios.png`.** São quatro situações: normal, com carga, com o motor alterado e com ruído na medição. O PID ganha na maioria. O Fuzzy PI se recupera melhor da carga. A rede neural cai em cima do PID, porque foi treinada para imitá-lo e não tinha como superá-lo.

Para rodar os testes, use `python -m pytest -q`. São 17. Um grupo compara o Python com o código C do Arduino e só roda se houver um compilador C instalado. Sem ele, aparece como pulado, e está tudo bem.

## Nível 2. Mexer no PID

```
python simulations/pid/motor_pid_simulation.py --kp 1 --ki 5 --kd 0.1
```

A janela compara os seus ganhos com os da primeira versão do projeto, que param longe da referência. Com `--ki 5`, o motor quase chega lá. Agora tente `--ki 20`: o erro some, mas a velocidade passa cerca de 20 % do ponto. Achar o meio-termo é sintonizar.

Sem nenhum número no comando, o programa usa os ganhos que o otimizador encontrou.

Para ver as regras do Fuzzy, rode `python simulations/fuzzy/fuzzy_controller.py`.

## Nível 3. Ir para a bancada

Os ganhos do repositório são de um motor didático e **não servem para o seu**. Comece pelo [roteiro de bancada](docs/roteiro_bancada.md), que traz a segurança, as medições e a ordem certa, e pela [lista de hardware](docs/hardware.md).

## Deu ruim?

| Sintoma | O que fazer |
|---|---|
| `python` não é reconhecido | No Windows, use `py` no lugar de `python`, ou reinstale marcando "Add python.exe to PATH". No Mac e no Linux, use `python3` |
| O PowerShell não deixa ativar o `.venv` | Rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo |
| O `pip install` falha no `numpy` | As versões são fixas e pedem Python 3.12 ou mais novo. Confira com `python --version` |
| A janela do gráfico não abre | Acrescente `--salvar grafico.png` ao comando do nível 2 e abra o arquivo |

## Por onde seguir

- [README.md](README.md), com a tabela completa e a leitura dos resultados
- [Comparação de sintonia](docs/comparacao_sintonia.md), a conta feita à mão contra o otimizador
- [Auditoria](auditoria/AUDITORIA.md), o que estava errado na primeira versão e como foi descoberto
- [`estudos/`](estudos), os estudos que nasceram daqui: clones e saturação, malhas em sequência, custo contra erro, forno não linear, tempo morto, fuzzy projetado e treino por reforço
