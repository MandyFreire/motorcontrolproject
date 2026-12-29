# Estudo: PID, tabela de ganhos e fuzzy em um forno acima de 500 °C

Um forno perde calor por radiação, que cresce com a quarta potência da temperatura. O mesmo PID serve a 200 e a 900 °C? A pergunta veio dos comentários do Marco Antônio e do Luciano no post.

**Tudo é simulação**, em um forno de laboratório com valores declarados na nota.

- Um PID ajustado a frio leva 5.151 s para acomodar de 500 para 900 °C. O melhor PID de ganhos fixos leva 1.790 s, e o PID com ganhos por tabela, 506 s.
- Fuzzy que escolhe os ganhos pela temperatura, com triângulos e saída constante, **é** a tabela interpolada.
- Fuzzy que olha só o erro não resolve: oscila a 900 °C. Olhando também a temperatura, fica perto da tabela, melhor em perturbação e pior em esforço de controle.

![Respostas](respostas.png)

Teoria, contas à mão, fontes e limites em [`nota.md`](nota.md). O roteiro de auditoria é a [seção 9](nota.md#9-passo-a-passo-para-auditoria).

## Rodar

```bash
cd estudos/forno_nao_linear
python conferir.py       # confere as contas por outro caminho, menos de 1 min
python comparar.py       # refaz os testes, 1 a 2 min
python sintonia.py       # refaz os ganhos, 3 min
```

## Arquivos

- `forno.py`: modelo, equilíbrio, linearização e limite de estabilidade.
- `controle.py`: regra SIMC, tabela e os fuzzy.
- `simular.py`: simulação em lote e índices de erro.
- `sintonia.py`, `comparar.py`, `estabilidade.py`, `sensibilidade.py`: experimentos.
- `gerar_c.py` e `custo_uno/`: versão em C e medição de custo no Arduino Uno.
- `resultados/`: ganhos, CSVs e o resumo com todas as tabelas.
