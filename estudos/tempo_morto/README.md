# Estudo: tempo morto e preditor de Smith no forno

Quando a potência pedida demora a fazer efeito, o PID que funcionava ainda serve? E um preditor resolve? A pergunta veio dos comentários do Luciano e do Marco Antônio no post.

**Tudo é simulação**, no mesmo forno do [estudo anterior](../forno_nao_linear/nota.md), agora com tempo morto de 30 a 960 s.

- O PID ajustado sem pensar no tempo morto aguenta cerca de 60 s. A conta sai à mão. Com 120 s ele não para de oscilar.
- Com o preditor de Smith, os mesmos ganhos voltam a funcionar. O preço aparece quando o modelo erra o atraso: com 960 s, 5 % de erro é o limite.
- Com a mesma exigência de robustez para os dois, o preditor com PID melhora o critério de 7 a 13 % sobre um PID bem ajustado.

![Respostas](respostas.png)

Teoria, contas à mão, fontes e limites em [`nota.md`](nota.md). O roteiro de auditoria é a [seção 9](nota.md#9-passo-a-passo-para-auditoria).

## Rodar

```bash
cd estudos/tempo_morto
python conferir.py       # confere as contas por outro caminho, menos de 1 min
python comparar.py       # refaz os testes, 1 min
python sintonia.py       # refaz os ganhos, 1 min
python sensibilidade.py  # refaz a sintonia com outras exigências, 1 min
python figura.py         # as duas figuras
```

## Arquivos

- `malha.py`: malha linear com tempo morto exato, robustez, resposta e margem de tempo morto.
- `sintonia.py`: critério, limites e otimização.
- `forno_atraso.py`: forno não linear com tempo morto e o preditor.
- `comparar.py`, `sensibilidade.py`, `figura.py`: testes e figuras.
- `conferir.py`: auditoria.
- `resultados/`: ganhos, CSVs e o resumo com todas as tabelas.
