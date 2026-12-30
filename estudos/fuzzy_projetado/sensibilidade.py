"""A conclusão muda com o critério ou com o otimizador? Cada caso refaz o ajuste.

Casos
    repo        o critério do repositório (motorlib/tuning.py): uma referência, ITAE, sem carga
    ativ_0.5    2ª rodada, atividade da tensão até metade da do PID publicado
    ativ_2      2ª rodada, até o dobro
    do_zero     2ª rodada, Sugeno de 2 entradas com partida aleatória, sem o PI ajustado

Todos são testados também nos 300 motores de comparar.py.
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

import sintonia as S
from comparar import sorteio
from leis import P0, SIGMA, TS, VMAX, WMAX, Ensaios, Mamdani, PIDLinear, PosicaoClamping, Sugeno, simular

F23 = 2 / 3 * WMAX
_z = np.zeros((1, S.N))
_LIMPO = Ensaios([P0], _z + F23, _z, [0], sigma=0.0)
_RUIDO = Ensaios([P0], _z + F23, _z, [0], sigma=SIGMA)
_t = np.arange(S.N) * TS


def custo_repo(lei):
    """Mesma conta de motorlib/tuning.custo, em lote."""
    W, _ = simular(lei, _LIMPO)
    _, U = simular(lei, _RUIDO)
    W, U = W[:, 0], U[:, 0]
    itae = (np.abs(F23 - W) * _t).sum(1) * TS / F23
    os = np.maximum(0, W.max(1) / F23 - 1) * 100
    J = itae + 10 * np.maximum(0, os - 5) ** 2 + 1e-3 * np.abs(np.diff(U, axis=1)).sum(1) / VMAX * 12
    return np.where(np.isfinite(J), J, 1e6)


def otimizar(caso, familia):
    repo = caso == "repo"
    if repo:
        S.custo = lambda lei, **k: custo_repo(lei)
    kw = {} if repo else {"rodada": "_v"}
    if caso.startswith("ativ_"):
        kw["tv_max"] = float(caso[5:])
    fixo = [(1 - 1e-9, 1), (0, 1e-9)] if repo else S.LIM["pid"][3:]     # b = 1, sem filtro
    if familia == "pid_repo":
        return S.otimizar(PosicaoClamping, S.LIM["pid_repo"], 1)
    if familia.startswith("mamdani"):
        tab = S.tabela_mamdani()
        return S.otimizar(lambda X: Mamdani(X, tab, familia.endswith("partida")), S.LIM["mamdani"], 1)
    if familia in ("pi", "pid"):
        return S.otimizar(PIDLinear, S.LIM[familia][:3] + fixo, 1, **kw)
    lim = S.LIM["sugeno2" if repo else familia + "_v"]
    lim = lim[:14] + fixo + lim[16:]
    x0 = None
    if caso != "do_zero":
        kp, ki, _, b, tm = otimizar(caso, "pi")[0]
        x0 = np.clip(S.pi_para_sugeno(kp, ki, b, tm), *np.array(lim).T)
    return S.otimizar(Sugeno, lim, 1, x0=x0, geracoes=500, **kw)


def tarefa(a):
    x, f, n = otimizar(*a)
    W, _ = simular(S.montar(a[1], x), TESTE)
    return a, {"x": [float(v) for v in x], "J": f, "iae": (np.abs(TESTE.R - W)[0].sum(1) * TS).tolist()}


TESTE = sorteio()
CASOS = [("repo", f) for f in ("sugeno2", "pid_repo", "mamdani", "mamdani_partida")]
CASOS += [("do_zero", "sugeno2")] + [(c, f) for c in ("ativ_0.5", "ativ_2") for f in ("sugeno2", "pi", "pid")]

if __name__ == "__main__":
    pedidos = [c for c in CASOS if not sys.argv[1:] or c[0] in sys.argv[1:]]
    pedidos.sort(key=lambda c: -len(c[1]) if c[0] != "repo" else 0)
    arq = S.RES / "sensibilidade.json"
    tudo = json.loads(arq.read_text()) if arq.exists() else {}
    with Pool(4, maxtasksperchild=1) as p:
        for (c, f), r in p.imap_unordered(tarefa, pedidos, chunksize=1):
            print(f"{c:9s} {f:16s} J = {r['J']:.4f}", flush=True)
            tudo.setdefault(c, {})[f] = r
    for c in ("repo", "ativ_0.5", "ativ_2"):
        for a, b in (("sugeno2", "pid_repo"),) if c == "repo" else (("sugeno2", "pi"), ("sugeno2", "pid")):
            if c in tudo and f"razao_{a}_{b}" not in tudo[c]:
                q = np.log(np.array(tudo[c][a]["iae"]) / np.array(tudo[c][b]["iae"]))
                tudo[c][f"razao_{a}_{b}"] = {"media": float(np.exp(q.mean())), "ganha_em": int((q < 0).sum())}
                print(c, a, "/", b, tudo[c][f"razao_{a}_{b}"])
    for c in tudo.values():
        for r in c.values():
            r.pop("iae", None)
    arq.write_text(json.dumps(tudo, indent=1))
