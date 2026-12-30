"""Ajuste dos controladores com o mesmo critério, os mesmos limites e o mesmo otimizador.

    minimizar   J = 1/2 * (IAE_ref/IAE_ref do PID publicado + IAE_carga/IAE_carga do PID publicado)
    sujeito a   sobressinal <= 5 % em cada referência
                atividade da tensão <= a do PID publicado
                Ms <= 1,6 na malha linearizada em torno do repouso

A razão é calculada em cada referência (30, 67 e 90 % da velocidade máxima) e depois vem a média.
Todos os ensaios têm ruído. O erro é medido na velocidade verdadeira.

Três rodadas, com esse mesmo critério:
    1ª  6 ensaios no motor nominal, regras livres
    2ª  16 ensaios com motor, referência e carga sorteados. No fuzzy, regras sem inversão e conjuntos
        mais largos que o ruído. Nomes terminados em _v.
    3ª  igual à 2ª, com 48 ensaios e partida no resultado da 2ª. Nomes terminados em _g.
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

from leis import (P0, SIGMA, TORQUE, TS, WMAX, Ensaios, Mamdani, PIDLinear, PosicaoClamping, Sugeno,
                  pico_sensibilidade, simular)
from otimizador import cma

AQUI = Path(__file__).parent
RES = AQUI / "resultados"
FRACOES = [0.30, 2 / 3, 0.90]
SEMENTES = [101, 102]
N, NC = 600, 300                      # 6 s, carga em 3 s
OS_MAX, MS_MAX = 5.0, 1.6
PUB = json.loads((AQUI.parents[1] / "results/ctms/ganhos.json").read_text())
X_PID = [PUB["pid"][k] for k in ("Kp", "Ki", "Kd")]
X_FZ = [PUB["fuzzy"][k] for k in ("Ke", "Kde", "Ku")]


def ensaios(fracoes=FRACOES, sementes=SEMENTES, **kw):
    R, s = [], []
    for f in fracoes:
        for q in sementes:
            R.append(np.full(N, f * WMAX))
            s.append(q + int(1000 * f))
    T = np.zeros((len(R), N))
    T[:, NC:] = TORQUE
    return Ensaios([P0] * len(R), R, T, s, **kw)


def ensaios_variados(n=16, semente=2027, sigma=SIGMA):
    """Motor em ±25 %, referência de 10 a 90 % e carga de 2 a 8 % do torque de partida."""
    g = np.random.default_rng(semente)
    ms, R, T = [], [], np.zeros((n, N))
    while len(ms) < n:
        p = P0.scaled(**{k: g.uniform(0.75, 1.25) for k in "JbKRL"})
        r = (0.1 + 0.8 * (len(ms) + g.uniform()) / n) * WMAX          # uma referência por faixa
        q = g.uniform(0.02, 0.08) * P0.K * P0.v_max / P0.R
        if r / p.dc_gain + q * p.R / p.K > 11.4:
            continue
        T[len(ms), NC:] = q
        ms.append(p)
        R.append(np.full(N, r))
    return Ensaios(ms, R, T, range(3000, 3000 + n), sigma=sigma)


TREINO = ensaios()
VARIADO = ensaios_variados()
GRANDE = ensaios_variados(48, 2028)


def medidas(lei, E=TREINO):
    W, U = simular(lei, E)
    err = np.abs(E.R - W)
    return {
        "iae_ref": err[:, :, :NC].sum(2) * TS,
        "iae_carga": err[:, :, NC:].sum(2) * TS,
        "os": np.maximum(0, (W[:, :, :NC] / E.R[:, :NC]).max(2) - 1) * 100,
        "tv": np.abs(np.diff(U, axis=2, prepend=0.0)).sum(2),
    }


BASE = medidas(PosicaoClamping(X_PID))
BASE_V = medidas(PosicaoClamping(X_PID), VARIADO)
CONJ = {"": (TREINO, BASE), "_v": (VARIADO, BASE_V), "_g": (GRANDE, medidas(PosicaoClamping(X_PID), GRANDE))}


def partes(nome):
    """'pid_v' -> ('pid', '_v')"""
    return (nome[:-2], nome[-2:]) if nome[-2:] in ("_v", "_g") else (nome, "")


def criterio(m, base=BASE):
    jr = (m["iae_ref"] / base["iae_ref"]).mean(1)
    jc = (m["iae_carga"] / base["iae_carga"]).mean(1)
    return jr, jc, 0.5 * (jr + jc)


def custo(lei, ms_max=MS_MAX, tv_max=1.0, rodada=""):
    E, base = CONJ[rodada]
    m = medidas(lei, E)
    tv = m["tv"].mean(1) / base["tv"].mean()
    ms = pico_sensibilidade(lei)
    J = (criterio(m, base)[2] + 1.0 * np.maximum(0, m["os"].max(1) - OS_MAX)
         + 20 * np.maximum(0, tv - tv_max) + 20 * np.maximum(0, ms - ms_max))
    if rodada and isinstance(lei, Sugeno):
        J = J + 0.05 * lei.regras_invertidas()
    return np.where(np.isfinite(J), J, 1e6)


K = 1 / P0.dc_gain
LIM = {
    "pid_repo": [(0, 20 * K), (0, 60 * K), (0, 0.5 * K)],
    "mamdani": [(0.1, 60), (0.1, 500), (0.001, 6)],
    "pid": [(0, 20 * K), (0, 60 * K), (0, 1.0 * K), (0, 1.5), (0, 0.10)],
}
LIM["pi"] = [LIM["pid"][0], LIM["pid"][1], (0, 1e-12), LIM["pid"][3], LIM["pid"][4]]   # Kd = 0
LIM["sugeno2"] = ([(0.01, 0.6), (0.003, 0.6), (0, 200 * K / 5), (0, 60 * K), (0, 20 * K), (0, 20 * K)]
                  + [(-1.5, 1.5)] * 8 + [(0, 1.5), (0, 0.10)])
LIM["sugeno3"] = LIM["sugeno2"] + [(-0.5 * K, 1.0 * K)] * 25
# 2ª rodada: picos de pelo menos 3 e 2 desvios do ruído, e nenhuma ação derivada negativa
LIM["sugeno2_v"] = [(3 * SIGMA, 0.6), (2 * SIGMA, 0.6)] + LIM["sugeno2"][2:]
LIM["sugeno3_v"] = LIM["sugeno2_v"] + [(0, 1.0 * K)] * 25


def pi_para_sugeno(kp, ki, b, tm, kd=None):
    """Passo 2 e 3 de Jantzen: o fuzzy linear que é igual ao PI (ou PID) já ajustado."""
    x = [0.10, 0.05, ki, ki, kp, kp] + [0.0] * 8 + [b, tm]
    return x + [kd] * 25 if kd is not None else x


def otimizar(cls, lim, semente, x0=None, geracoes=400, pop=48, sigma=0.2, **kw):
    """Sem x0, uma evolução diferencial acha a região. Depois vêm duas buscas CMA-ES,
    a segunda com o dobro de candidatos."""
    f = lambda X: custo(cls(X), **kw)
    n0 = 0
    if x0 is None:
        r = differential_evolution(lambda X: f(X.T), lim, seed=semente, maxiter=150, popsize=60 // len(lim),
                                   tol=1e-7, atol=1e-7, polish=False, vectorized=True, updating="deferred",
                                   mutation=(0.4, 0.9), recombination=0.85, init="sobol")
        x0, n0 = r.x, int(r.nit + 1) * (60 // len(lim)) * len(lim)
    x, _, n1 = cma(f, lim, x0, sigma, semente, geracoes, pop)
    x, J, n2 = cma(f, lim, x, sigma, semente + 100, geracoes, 2 * pop)
    return x, J, n0 + n1 + n2


@lru_cache
def tabela_mamdani():
    from motorlib.fuzzy import surface_table
    return surface_table()[1]


def tarefa(arg):
    nome, s = arg
    if nome == "pid_repo":
        return nome, s, *otimizar(PosicaoClamping, LIM["pid_repo"], s)
    if nome in ("mamdani", "mamdani_partida"):
        tab = tabela_mamdani()
        return nome, s, *otimizar(lambda X: Mamdani(X, tab, nome.endswith("partida")), LIM["mamdani"], s)
    fam, rodada = partes(nome)
    kw = {"rodada": rodada}
    if rodada == "_g":                             # refina o resultado da 2ª rodada, semente por semente
        antes = json.loads((RES / "ganhos.json").read_text())[fam + "_v"][str(s)]["x"]
        cls, lim = (Sugeno, LIM[fam + "_v"]) if fam.startswith("sugeno") else (PIDLinear, LIM[fam])
        return nome, s, *cma(lambda X: custo(cls(X), **kw), lim, antes, 0.1, s, 350, 64)
    if fam in ("pi", "pid"):
        return nome, s, *otimizar(PIDLinear, LIM[fam], s, **kw)
    antes = json.loads((RES / "ganhos.json").read_text())
    kp, ki, kd, b, tm = antes[nome.replace("sugeno2", "pi").replace("sugeno3", "pid")][str(s)]["x"]
    lim = LIM[nome]                                # parte do PI ou do PID já ajustado
    x0 = np.clip(pi_para_sugeno(kp, ki, b, tm, kd if fam == "sugeno3" else None), *np.array(lim).T)
    r = otimizar(Sugeno, lim, s, x0=x0, geracoes=500, **kw)
    if nome == "sugeno3_v":                        # segunda partida: o Sugeno de 2 entradas já ajustado
        x2 = min(antes["sugeno2_v"].values(), key=lambda q: q["J"])["x"]
        r2 = otimizar(Sugeno, lim, s + 10, x0=np.concatenate([x2, np.zeros(25)]), geracoes=500, sigma=0.1, **kw)
        r = (*min(r, r2, key=lambda q: q[1])[:2], r[2] + r2[2])
    return nome, s, *r


LEI = {"pid_repo": PosicaoClamping, "pi": PIDLinear, "pid": PIDLinear, "sugeno2": Sugeno, "sugeno3": Sugeno}


def montar(nome, x):
    if nome.startswith("mamdani"):
        return Mamdani(x, tabela_mamdani(), nome.endswith("partida"))
    return LEI[partes(nome)[0]](x)


if __name__ == "__main__":
    from multiprocessing import Pool
    arq = RES / "ganhos.json"
    etapas = [sys.argv[1:]] if sys.argv[1:] else [
        ["pid_repo", "mamdani", "mamdani_partida", "pi", "pid", "pi_v", "pid_v"],
        ["sugeno2", "sugeno3", "sugeno2_v"], ["sugeno3_v"], ["pi_g", "pid_g", "sugeno2_g", "sugeno3_g"]]
    for nomes in etapas:                           # os Sugeno partem dos ganhos da primeira etapa
        tudo = json.loads(arq.read_text()) if arq.exists() else {}
        with Pool(4) as p:
            for nome, s, x, f, n in p.imap_unordered(tarefa, [(a, s) for a in nomes for s in (1, 2, 3)]):
                print(f"{nome:16s} semente {s}  J = {f:.4f}  avaliações {n}", flush=True)
                tudo.setdefault(nome, {})[str(s)] = {"x": [float(v) for v in x], "J": f, "avaliacoes": n}
        arq.write_text(json.dumps(tudo, indent=1))
