"""Sintonia dos controladores com o MESMO critério, o mesmo otimizador e a mesma semente.

    J = média(IAE / IAE_mínimo) + 10 * média(max(0, sobressinal% - 5)^2) + 10 * média|du|

Três degraus de subida de 100 °C (200->300, 500->600 e 800->900) e, para o termo de esforço,
três patamares com ruído de 0,5 °C no termopar. IAE_mínimo é o limite físico de cada degrau.
Cada lei (PID e fuzzy no erro) é sintonizada uma vez para as três faixas juntas e uma vez em
cada faixa. Os ganhos por faixa viram a tabela em 250, 550 e 850 °C, que depois é refinada
inteira no mesmo critério.
Uso: python sintonia.py. Gera resultados/ganhos.json em cerca de 2 min com 4 núcleos.
"""
import json
import pathlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import differential_evolution

from controle import PONTOS, fixo, interp, tabela, zhao
from forno import Forno
from simular import iae_minimo, indices, simular

AQUI = pathlib.Path(__file__).resolve().parent
FAIXAS = {"frio": [(200, 300)], "medio": [(500, 600)], "quente": [(800, 900)],
          "todas": [(200, 300), (500, 600), (800, 900)]}
RUIDO, OS_MAX, W_OS, W_TV, N = 0.5, 5.0, 10.0, 10.0, 2500

# limites de cada parâmetro; a busca é em escala log
LIM = {"pid": [(2e-3, 0.2), (1e-6, 1e-3), (1e-3, 10)],             # Kp, Ki, Kd
       "fuzzy": [(5e-3, 0.4), (10, 1000), (1, 300), (5e-3, 10)]}   # Ku, Tu, Se, Sde


def fabricar(lei, x):
    """x: (n_par,) ou (n_par, lote). Ganhos únicos, sem olhar a temperatura."""
    return fixo(*x) if lei == "pid" else zhao(*x)


def por_temperatura(lei, x):
    """x: 3 valores (250, 550 e 850 °C) para cada parâmetro da lei, com ou sem lote."""
    t = np.asarray(x).reshape(len(LIM[lei]), len(PONTOS), *np.shape(x)[1:])
    if lei == "pid":
        return tabela(*t)
    return zhao(*(lambda y, c=c: interp(y, PONTOS, c) for c in t))


def controladores(g):
    """Os quatro controladores comparados, a partir de resultados/ganhos.json."""
    return {"PID fixo": fixo(*g["pid_todas"]["x"]),
            "PID por tabela": por_temperatura("pid", g["pid_tabela"]["x"]),
            "Fuzzy no erro": zhao(*g["fuzzy_todas"]["x"]),
            "Fuzzy no erro e na temperatura": por_temperatura("fuzzy", g["fuzzy_tabela"]["x"])}


def custo(X, lei, faixa, por_T=False, detalhe=False, w_tv=W_TV, f=Forno()):
    """X: (n_par, candidatos) em ln."""
    X = np.atleast_2d(X.T).T
    faixas = FAIXAS[faixa]
    m, nf = X.shape[1], len(faixas)
    T0 = np.repeat([a for a, _ in faixas] + [b for _, b in faixas], m).astype(float)
    r = np.repeat([b for _, b in faixas] * 2, m).astype(float)
    sig = np.repeat([0.0] * nf + [RUIDO] * nf, m)
    s = simular(f, (por_temperatura if por_T else fabricar)(lei, np.tile(np.exp(X), 2 * nf)),
                np.broadcast_to(r, (N, len(r))), T0, N, ruido=sig, lote=len(r))
    i = indices(s["T"][:, :nf * m], r[:nf * m])
    minimo = np.repeat([iae_minimo(f, a, b) for a, b in faixas], m)
    iae = (i["IAE"] / minimo).reshape(nf, m)
    os_ = i["OS"].reshape(nf, m)
    tv = np.abs(np.diff(s["u"][:, nf * m:], axis=0)).mean(0).reshape(nf, m)
    J = iae.mean(0) + W_OS * (np.maximum(0, os_ - OS_MAX) ** 2).mean(0) + w_tv * tv.mean(0)
    J = np.where(np.isfinite(J), J, 1e9)
    return (J, iae, os_, tv) if detalhe else J


def resumo(x, lei, faixa, por_T=False, w_tv=W_TV, f=Forno()):
    J, iae, os_, tv = custo(np.log(x)[:, None], lei, faixa, por_T, True, w_tv, f)
    return {"x": list(map(float, x)), "J": float(J[0]), "iae_rel": iae[:, 0].tolist(),
            "sobressinal_pct": os_[:, 0].tolist(), "du_medio": tv[:, 0].tolist()}


def sintonizar(lei, faixa, seed=1, w_tv=W_TV, f=Forno()):
    """Ganhos únicos para a faixa pedida."""
    r = differential_evolution(custo, np.log(LIM[lei]), args=(lei, faixa, False, False, w_tv, f),
                               seed=seed, maxiter=60, popsize=15, tol=1e-5, polish=False,
                               vectorized=True, updating="deferred")
    return resumo(np.exp(r.x), lei, faixa, w_tv=w_tv, f=f)


def refinar(lei, x0, seed=1, w_tv=W_TV, f=Forno()):
    """Parte dos ganhos de cada faixa e ajusta a tabela inteira (até 1,6 vez para cima ou para
    baixo) no critério das três faixas, já com a interpolação funcionando."""
    c = np.log(x0)
    r = differential_evolution(custo, np.c_[c - np.log(1.6), c + np.log(1.6)], x0=c,
                               args=(lei, "todas", True, False, w_tv, f), seed=seed, maxiter=60,
                               popsize=6, tol=1e-5, polish=False, vectorized=True,
                               updating="deferred")
    return resumo(np.exp(r.x), lei, "todas", True, w_tv, f)


def tudo(w_tv=W_TV, sementes=(1, 2), leis=tuple(LIM), f=Forno()):
    g = {}
    with ProcessPoolExecutor(4) as ex:
        um = {(l, z, s): ex.submit(sintonizar, l, z, s, w_tv, f)
              for z in ("todas", "frio", "medio", "quente") for l in leis for s in sementes}
        for l in leis:
            for z in FAIXAS:
                g[f"{l}_{z}"] = um[l, z, 1].result()
        for l in leis:                         # x0: parâmetro por parâmetro, frio-médio-quente
            x0 = np.array([g[f"{l}_{z}"]["x"] for z in ("frio", "medio", "quente")]).T.ravel()
            g[f"{l}_tabela_congelada"] = resumo(x0, l, "todas", True, w_tv, f)
            for s in sementes:
                um[l, "tabela", s] = ex.submit(refinar, l, x0, s, w_tv, f)
        for l in leis:
            g[f"{l}_tabela"] = um[l, "tabela", 1].result()
        for (l, z, s), fut in um.items():     # a segunda semente só confere a primeira
            if s == 2:
                g[f"{l}_{z}"].update(J_semente_2=fut.result()["J"], x_semente_2=fut.result()["x"])
    return g


if __name__ == "__main__":
    g = tudo()
    (AQUI / "resultados").mkdir(exist_ok=True)
    (AQUI / "resultados" / "ganhos.json").write_text(json.dumps(g, indent=1) + "\n")
    for n, d in g.items():
        print(f"{n:22s} J = {d['J']:.4f} / {d.get('J_semente_2', np.nan):.4f}",
              "IAE/min", np.round(d["iae_rel"], 2), "OS", np.round(d["sobressinal_pct"], 1),
              "du", np.round(d["du_medio"], 3), "x =", [f"{v:.4g}" for v in d["x"]])
