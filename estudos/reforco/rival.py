"""Os rivais mais fortes na régua da 2ª rodada. Grava resultados/rival.json. Cerca de 5 min em 4 núcleos.

pid_inc2      PID completo na forma incremental do estudo do fuzzy, com o filtro livre (5 números)
sugeno3_inc2  o melhor fuzzy do estudo anterior, reajustado (41 números)
tm            o PID completo daqui (forma de posição) com outros filtros, para ver se 0,10 s o prejudica
"""
import json
from multiprocessing import Pool

import numpy as np

import rede
from criterio import BASE_G, BASE_S, GRANDE, MS_MAX, OS_MAX, SEQ, custo2, iae_tv, resumo
from leis import pico_sensibilidade, simular as simular_leis
from otimizador import cma
from sintonia import LIM as LIM_F, criterio as crit, montar as montar_f
from treino import LIM

FUZZY = json.loads((rede.AQUI.parent / "fuzzy_projetado/resultados/ganhos.json").read_text())


def custo_inc(lei):
    """custo2 para as leis incrementais de leis.py. Regras fora de ordem pagam o mesmo que no estudo do fuzzy."""
    m = resumo(*simular_leis(lei, GRANDE), GRANDE)
    q, tv = iae_tv(*simular_leis(lei, SEQ), SEQ)
    a = (crit(m, BASE_G)[2] + np.maximum(0, m["os"].max(1) - OS_MAX) + 20 * np.maximum(0, m["tv"].mean(1) / BASE_G["tv"].mean() - 1)
         + 20 * np.maximum(0, pico_sensibilidade(lei) - MS_MAX))
    b = (q / BASE_S[0]).mean(1) + 20 * np.maximum(0, tv.mean(1) / BASE_S[1].mean() - 1)
    J = 0.5 * (a + b)
    if hasattr(lei, "regras_invertidas"):
        J = J + 0.05 * lei.regras_invertidas()
    return np.where(np.isfinite(J), J, 1e6)


def tarefa(a):
    nome, s = a
    if nome == "tm":
        rede.TM = s
        f, lim, x, g, pop = lambda X: custo2(rede.Linear(X)), LIM["pid4"], [39.4, 85.5, 4.0, 0.45], 100, 24
        s_ = 1
    else:
        fam = "pid_g" if nome == "pid_inc2" else "sugeno3_g"
        f, lim = lambda X: custo_inc(montar_f(fam, X)), LIM_F["pid" if fam == "pid_g" else "sugeno3_v"]
        x, g, pop, s_ = min(FUZZY[fam].values(), key=lambda r: r["J"])["x"], *((120, 24) if fam == "pid_g" else (250, 32)), s
    x, _, _ = cma(f, lim, x, 0.2 if nome != "sugeno3_inc2" else 0.1, s_, g, pop)
    x, c, _ = cma(f, lim, x, 0.1 if nome != "sugeno3_inc2" else 0.05, s_ + 100, g, pop)
    return nome, s, {"x": [float(v) for v in x], "J": float(c)}


if __name__ == "__main__":
    tudo = {}
    casos = [("sugeno3_inc2", s) for s in (1, 2, 3)] + [("pid_inc2", s) for s in (1, 2, 3)] + [("tm", v) for v in (0.03, 0.06, 0.10, 0.14, 0.18)]
    with Pool(4) as p:
        for nome, s, r in p.imap_unordered(tarefa, casos):
            tudo.setdefault(nome, {})[str(s)] = r
            print(nome, s, round(r["J"], 4), flush=True)
    (rede.RES / "rival.json").write_text(json.dumps(tudo, indent=1))
