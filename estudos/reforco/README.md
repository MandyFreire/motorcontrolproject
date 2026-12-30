# Estudo: treino por reforço a partir da rede que copia o PID

A rede publicada copiou o PID, então o teto dela era o PID. O Alexandre sugeriu, nos comentários do post, continuar o treino por reforço a partir dessa cópia.

**Tudo é simulação**, no motor didático do repositório.

- A rede treinada erra 20,1 % menos que a cópia publicada.
- Contra um PID ajustado com os mesmos recursos, a vantagem cai para 2 a 5 %.
- Começar do clone deixou o treino rápido e confiável. Do zero, só uma de três tentativas superou o PID.
- O reforço explorou duas brechas da régua, e uma vantagem de 11,8 % virou 5,2 % depois de fechadas.
- A rede publicada não funciona com o motor girando ao contrário. O PID funciona.

![Aprendizado](aprendizado.png)

Teoria, contas à mão, fontes e limites em [`nota.md`](nota.md). O roteiro de auditoria é a [seção 9](nota.md#9-passo-a-passo-para-auditoria).

## Rodar

```bash
cd estudos/reforco
python conferir.py   # confere as contas por outro caminho, menos de 1 min
python testar.py     # refaz os testes, cerca de 1 min
python figura.py     # as duas figuras
python rival.py      # reajusta o PID e o fuzzy, cerca de 6 min em 4 núcleos
python treino.py     # refaz todos os treinos, cerca de 1 h em 4 núcleos
```

## Arquivos

- `rede.py`: a rede e o PID na mesma forma, com a simulação em lote.
- `criterio.py`: a régua das três rodadas.
- `treino.py`: clonagem e reforço.
- `rival.py`: PID e fuzzy reajustados na régua nova.
- `testar.py`, `figura.py`: testes e figuras.
- `conferir.py`: auditoria.
- `gerar_c.py` e `custo_uno/`: a rede em C e a medição de ciclos.
- `resultados/`: pesos, CSVs e o resumo com todas as tabelas.
