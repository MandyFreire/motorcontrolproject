# Estudo: um fuzzy mais bem desenhado contra o PID

Um fuzzy bem projetado sempre supera o PID? A provocação veio do Marco Antônio nos comentários do post. Aqui o fuzzy é um Sugeno de ordem zero, incremental, com uma entrada a mais.

**Tudo é simulação**, no motor didático do repositório.

- O fuzzy publicado era mesmo mal projetado. O novo erra 41,5 % menos que ele e 22,5 % menos que o PID publicado.
- Com os mesmos recursos dados ao PID, a vantagem do fuzzy cai para 2,3 %, com 41 números para ajustar contra 5.
- Ajustado com poucos ensaios, o fuzzy ganha do PID no ajuste e fica 56 % pior em ensaios novos.

![Respostas](respostas.png)

Teoria, contas à mão, fontes e limites em [`nota.md`](nota.md). O roteiro de auditoria é a [seção 9](nota.md#9-passo-a-passo-para-auditoria).

## Rodar

```bash
cd estudos/fuzzy_projetado
python conferir.py       # confere as contas por outro caminho, menos de 1 min
python comparar.py       # refaz os testes, cerca de 1 min
python figura.py         # as duas figuras
python sensibilidade.py  # refaz o ajuste com outros critérios, cerca de 5 min
python sintonia.py       # refaz todos os ganhos, 22 min em 4 núcleos
```

## Arquivos

- `leis.py`: PID, Sugeno e fuzzy publicado, com a simulação em lote.
- `otimizador.py`: CMA-ES.
- `sintonia.py`: critério, limites e as três rodadas de ajuste.
- `comparar.py`, `sensibilidade.py`, `figura.py`: testes e figuras.
- `conferir.py`: auditoria.
- `gerar_c.py` e `custo_uno/`: as leis em C e a medição de ciclos.
- `resultados/`: ganhos, CSVs e o resumo com todas as tabelas.
