"""Testes em situações que não entraram na sintonia. Lê resultados/ganhos.json.

Grava resultados/degraus.csv, perturbacoes.csv, fornos.csv, resumo.md e series.npz.
Uso: python comparar.py. Menos de 1 min.
"""
import csv
import json

import numpy as np

from controle import TS, fixo
from forno import Forno
from simular import iae_minimo, indices, simular
from sintonia import AQUI, controladores

SAIDA = AQUI / "resultados"
DEGRAUS = [(150, 250), (350, 450), (650, 750), (500, 900), (300, 900), (900, 600), (500, 400)]
PONTOS_PERT = (300, 600, 900)
N_FORNOS, VAR = 200, 0.25


def grava(nome, linhas):
    with open(SAIDA / nome, "w", newline="") as h:
        w = csv.DictWriter(h, linhas[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


def arred(v):
    return float(f"{float(v):.6g}")


def todos():
    g = json.loads((SAIDA / "ganhos.json").read_text())
    c = controladores(g)
    c["PID sintonizado a frio"] = fixo(*g["pid_frio"]["x"])
    c["PID sintonizado a quente"] = fixo(*g["pid_quente"]["x"])
    return c


def fornos_sorteados(seed=0):
    r = np.random.default_rng(seed)
    b = Forno()
    return b.com(**{k: getattr(b, k) * r.uniform(1 - VAR, 1 + VAR, N_FORNOS)
                    for k in ("C", "Ce", "Ge", "Gp", "hA", "tm")})


def main():
    f, C = Forno(), todos()
    series, L = {}, []
    for a, b in DEGRAUS:                                    # sem ruído
        n = 6000
        for nome, c in C.items():
            s = simular(f, c, np.full(n, float(b)), a, n)
            i = indices(s["T"], b)
            L.append({"de": a, "para": b, "controlador": nome,
                      "IAE_rel": arred(i["IAE"][0] / iae_minimo(f, a, b)) if b > a else "",
                      **{k: arred(v[0]) for k, v in i.items()}})
            series[f"degrau|{a}|{b}|{nome}"] = np.c_[s["T"], s["u"]].astype(np.float32)[::5]
    for nome, c in C.items():                               # os três degraus da sintonia, para a figura
        for a, b in ((200, 300), (500, 600), (800, 900)):
            s = simular(f, c, np.full(2500, float(b)), a, 2500)
            series[f"degrau|{a}|{b}|{nome}"] = np.c_[s["T"], s["u"]].astype(np.float32)[::5]
    grava("degraus.csv", L)

    P = []
    n, t0 = 6000, 100
    deg = np.ones(n)
    for tipo, fator in (("porta entreaberta, perda 30 % maior", 1.3), ("queda de 15 % na potência", 0.85)):
        v = deg.copy()
        v[t0:] = fator
        for T in PONTOS_PERT:
            for nome, c in C.items():
                s = simular(f, c, np.full(n, float(T)), T, n,
                            **{"perda" if fator > 1 else "potencia": v})
                e = np.abs(s["T"][t0:] - T)
                fora = np.nonzero(e[:, 0] > 1.0)[0]
                P.append({"perturbacao": tipo, "T": T, "controlador": nome,
                          "desvio_max_C": arred(e.max()), "IAE": arred(e.sum() * TS),
                          "ISE": arred((e ** 2).sum() * TS),
                          "ITAE": arred((np.arange(len(e))[:, None] * e).sum() * TS),
                          "volta_a_1C_s": 0 if len(fora) == 0 else
                          float("inf") if fora[-1] == len(e) - 1 else int(fora[-1] + 1)})
                series[f"pert|{tipo[:5]}|{T}|{nome}"] = np.c_[s["T"], s["u"]].astype(np.float32)[::5]
    grava("perturbacoes.csv", P)

    F, fs = [], fornos_sorteados()                          # 200 fornos diferentes do de projeto
    for a, b in ((200, 300), (500, 600), (800, 900)):
        n = 4000
        for nome, c in C.items():
            s = simular(fs, c, np.full(n, float(b)), a, n, ruido=0.5, seed=7, lote=N_FORNOS)
            i = indices(s["T"], b)
            for j in range(N_FORNOS):
                F.append({"forno": j, "de": a, "para": b, "controlador": nome,
                          **{k: arred(i[k][j]) for k in ("IAE", "OS", "ts")}})
    grava("fornos.csv", F)
    np.savez_compressed(SAIDA / "series.npz", **series)
    resumo(L, P, F)


def num(v, c=2):
    return "não voltou" if v == float("inf") else f"{v:.{c}f}".replace(".", ",")


def resumo(L, P, F):
    nomes = list(dict.fromkeys(d["controlador"] for d in L))
    M = ["# Resultados dos testes", "", "Gerado por `comparar.py`. Tudo é simulação.", ""]
    for titulo, chave, casas in (("IAE dividido pelo mínimo físico (só subidas)", "IAE_rel", 2),
                                 ("IAE (°C·s)", "IAE", 0), ("ISE (°C²·s)", "ISE", 0),
                                 ("ITAE (°C·s²)", "ITAE", 0), ("Sobressinal (% do degrau)", "OS", 1),
                                 ("Acomodação em ±2 % do degrau (s)", "ts", 0)):
        cols = [(a, b) for a, b in DEGRAUS if chave != "IAE_rel" or b > a]
        M += [f"## Degraus: {titulo}", "", "| Controlador | " + " | ".join(f"{a}→{b}" for a, b in cols) + " |",
              "|---" * (len(cols) + 1) + "|"]
        for n in nomes:
            v = {(d["de"], d["para"]): d[chave] for d in L if d["controlador"] == n}
            M.append(f"| {n} | " + " | ".join(num(v[c], casas) for c in cols) + " |")
        M.append("")
    for tipo in dict.fromkeys(d["perturbacao"] for d in P):
        for titulo, chave, casas in (("maior desvio (°C)", "desvio_max_C", 2), ("IAE (°C·s)", "IAE", 0),
                                     ("tempo até voltar a ±1 °C (s)", "volta_a_1C_s", 0)):
            M += [f"## Perturbação: {tipo}, {titulo}", "",
                  "| Controlador | " + " | ".join(f"{T} °C" for T in PONTOS_PERT) + " |", "|---|---|---|---|"]
            for n in nomes:
                v = {d["T"]: d[chave] for d in P if d["controlador"] == n and d["perturbacao"] == tipo}
                M.append(f"| {n} | " + " | ".join(num(v[T], casas) for T in PONTOS_PERT) + " |")
            M.append("")
    M += [f"## {N_FORNOS} fornos sorteados, parâmetros ±{VAR * 100:.0f} %, com ruído de 0,5 °C", "",
          "| Controlador | Degrau | IAE mediano | Sobressinal mediano | Sobressinal, pior de 20 | Fornos acima de 10 % |",
          "|---|---|---|---|---|---|"]
    for a in (200, 500, 800):
        for n in nomes:
            d = [x for x in F if x["controlador"] == n and x["de"] == a]
            o = np.array([x["OS"] for x in d])
            M.append(f"| {n} | {a}→{a + 100} | {num(np.median([x['IAE'] for x in d]), 0)} | {num(np.median(o), 1)} % | "
                     f"{num(np.percentile(o, 95), 1)} % | {(o > 10).sum()} |")
    (SAIDA / "resumo.md").write_text("\n".join(M) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
