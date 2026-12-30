"""Testes com os ganhos prontos. Nenhum destes ensaios foi usado no ajuste.

Grava resultados/*.csv e resultados/resumo.md.
"""
import csv
import json

import numpy as np

from leis import P0, SIGMA, TORQUE, TS, VMAX, WMAX, Ensaios, pico_sensibilidade, simular
from sintonia import (GRANDE, RES, TREINO, VARIADO, X_FZ, X_PID, ensaios, medidas, montar)

NOMES = {
    "pid_pub": "PID publicado", "mamdani_pub": "Fuzzy publicado",
    "pid_repo": "PID publicado, reajustado", "mamdani": "Fuzzy publicado, reajustado",
    "mamdani_partida": "Fuzzy publicado + partida",
    "pi": "PI completo", "sugeno2": "Sugeno 2 entradas",
    "pid": "PID completo", "sugeno3": "Sugeno 3 entradas",
}
NOMES |= {f"{k}{r}": f"{NOMES[k]}, {n}ª rodada" for r, n in (("_v", 2), ("_g", 3)) for k in ("pi", "sugeno2", "pid", "sugeno3")}
AJUSTADOS = ["pid_repo", "mamdani", "mamdani_partida", "pi", "sugeno2", "pid", "sugeno3",
             "pi_v", "sugeno2_v", "pid_v", "sugeno3_v", "pi_g", "sugeno2_g", "pid_g", "sugeno3_g"]


def carregar():
    g = json.loads((RES / "ganhos.json").read_text())
    x = {"pid_pub": ("pid_repo", X_PID), "mamdani_pub": ("mamdani", X_FZ)}
    for nome in AJUSTADOS:
        x[nome] = (nome, min(g[nome].values(), key=lambda r: r["J"])["x"])
    return {k: montar(*v) for k, v in x.items()}


def gravar(arq, cab, linhas):
    with open(RES / arq, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows([[f"{v:.6g}" if isinstance(v, float) else v for v in l] for l in linhas])


def md(titulo, cab, linhas):
    return "\n".join([f"### {titulo}", "", "| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)]
                     + ["| " + " | ".join(l) + " |" for l in linhas]) + "\n"


def relativo(leis, E):
    """J, IAE_ref, IAE_carga e atividade em relação ao PID publicado, nos ensaios E."""
    b = medidas(leis["pid_pub"], E)
    out = {}
    for k, l in leis.items():
        m = medidas(l, E)
        r, c = (m["iae_ref"] / b["iae_ref"]).mean(), (m["iae_carga"] / b["iae_carga"]).mean()
        out[k] = [(r + c) / 2, r, c, m["os"].max(), m["tv"].mean() / b["tv"].mean()]
    return out


def sorteio(n=300, semente=7, var=0.25, sigma=SIGMA):
    """Motor com J, b, K, R e L em ±25 %. Quatro patamares de referência de 2,5 s e quatro degraus
    de carga de 0 a 8 % do torque de partida. Descarta o que pediria mais de 11,4 V."""
    g = np.random.default_rng(semente)
    ms, R, T = [], [], []
    while len(ms) < n:
        p = P0.scaled(**{k: g.uniform(1 - var, 1 + var) for k in "JbKRL"})
        r, q = g.uniform(0.15, 0.9, 4) * WMAX, g.uniform(0, 0.08, 4) * P0.K * VMAX / P0.R
        if max(r) / p.dc_gain + max(q) * p.R / p.K > 11.4:
            continue
        ms.append(p)
        R.append(np.repeat(r, 250))
        T.append(np.roll(np.repeat(q, 250), 125))
    T = np.array(T)
    T[:, :125] = 0
    return Ensaios(ms, R, T, range(5000, 5000 + n), sigma=sigma)


def main():
    leis = carregar()
    ordem = list(leis)
    texto = ["# Resultados do estudo do fuzzy projetado", "",
             "Simulação. Gerado por `comparar.py`. Tudo relativo ao PID publicado, que vale 1.", ""]
    cab = ["Controlador", "J", "Erro na referência", "Erro com carga", "Sobressinal máx. (%)", "Atividade da tensão"]

    def bloco(titulo, arq, E):
        r = relativo(leis, E)
        gravar(arq, ["controlador", "J", "iae_ref", "iae_carga", "sobressinal", "atividade"], [[k, *map(float, r[k])] for k in ordem])
        texto.append(md(titulo, cab, [[NOMES[k]] + [f"{v:.3f}" if i != 3 else f"{v:.1f}" for i, v in enumerate(r[k])] for k in ordem]))
        return r

    bloco("Ensaios do ajuste da 1ª rodada", "ajuste.csv", TREINO)
    bloco("Ensaios do ajuste da 2ª rodada", "ajuste_v.csv", VARIADO)
    bloco("Ensaios do ajuste da 3ª rodada", "ajuste_g.csv", GRANDE)
    bloco("Outras 20 sementes de ruído, mesmas referências", "ruido_novo.csv", ensaios(sementes=range(900, 920)))
    bloco("Sem ruído", "sem_ruido.csv", ensaios(sementes=[1], sigma=0.0))
    bloco("Ruído 4 vezes maior", "ruido_4x.csv", ensaios(sementes=range(900, 920), sigma=4 * SIGMA))
    bloco("Medição quantizada em 2 % da referência e 1 amostra de atraso", "quantizado.csv",
          ensaios(sementes=range(900, 920), quant=0.02 * 2 / 3 * WMAX, atraso=1))

    fr = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    linhas = []
    for f in fr:
        r = relativo(leis, ensaios([f], range(900, 920)))
        linhas.append([f, *[float(r[k][0]) for k in ordem]])
    gravar("referencias.csv", ["fracao", *ordem], linhas)
    texto.append(md("J por tamanho da referência (fração da velocidade máxima)", ["Controlador"] + [f"{f:.0%}" for f in fr],
                    [[NOMES[k]] + [f"{l[i + 1]:.3f}" for l in linhas] for i, k in enumerate(ordem)]))

    E = sorteio()
    iae, tv, so = {}, {}, {}
    for k in ordem:
        W, U = simular(leis[k], E)
        iae[k] = np.abs(E.R - W)[0].sum(1) * TS
        tv[k] = np.abs(np.diff(U[0], axis=1, prepend=0.0)).sum(1)
        so[k] = np.maximum(0, W[0, :, :125].max(1) / E.R[:, 0] - 1) * 100     # partida, ainda sem carga
    gravar("motores.csv", ["ensaio"] + [f"iae_{k}" for k in ordem] + [f"tv_{k}" for k in ordem]
           + [f"sobressinal_{k}" for k in ordem],
           [[i, *[float(iae[k][i]) for k in ordem], *[float(tv[k][i]) for k in ordem],
             *[float(so[k][i]) for k in ordem]] for i in range(E.S)])
    g = np.random.default_rng(0)

    def par(a, b):
        q = np.log(iae[a] / iae[b])
        bo = np.exp([g.choice(q, len(q)).mean() for _ in range(2000)])
        return np.exp(q.mean()), *np.percentile(bo, [2.5, 97.5]), int((q < 0).sum())

    linhas = []
    for k in ordem:
        m, lo, hi, v = par(k, "pid_pub")
        linhas.append([NOMES[k], f"{np.median(iae[k]):.4f}", f"{np.percentile(iae[k], 95):.4f}", f"{m:.3f} ({lo:.3f} a {hi:.3f})",
                       str(v), f"{tv[k].mean() / tv['pid_pub'].mean():.3f}",
                       f"{np.median(so[k]):.1f} / {np.percentile(so[k], 95):.1f}", str(int((so[k] > 5).sum()))])
    texto.append(md("300 motores e sequências sorteados", ["Controlador", "IAE mediano (rad)", "IAE percentil 95",
                    "Razão para o PID publicado (IC 95 %)", "Ganha em (de 300)", "Atividade da tensão",
                    "Sobressinal na partida, mediana / p95 (%)", "Partidas acima de 5 % (de 300)"], linhas))
    linhas = []
    for a, b in (("sugeno2", "pi"), ("sugeno3", "pid"), ("sugeno2_v", "pi_v"), ("sugeno3_v", "pid_v"),
                 ("sugeno2_g", "pi_g"), ("sugeno3_g", "pid_g"), ("sugeno2_g", "pid_g"),
                 ("sugeno3_g", "pid_v"), ("sugeno3_g", "mamdani_pub"), ("pid_g", "pid_pub"), ("mamdani_partida", "mamdani")):
        m, lo, hi, v = par(a, b)
        linhas.append([f"{NOMES[a]} / {NOMES[b]}", f"{m:.4f} ({lo:.4f} a {hi:.4f})", f"{v} de 300"])
    texto.append(md("Comparações par a par nos 300 motores", ["Razão de IAE", "Média geométrica (IC 95 %)", "O primeiro ganha em"], linhas))

    # as três sementes, para mostrar quanto o resultado depende da busca
    g_ = json.loads((RES / "ganhos.json").read_text())
    linhas, bruto = [], []
    for r in ("", "_v", "_g"):
        for a, b in (("sugeno2", "pi"), ("sugeno3", "pid")):
            for s in ("1", "2", "3"):
                q = []
                for k in (a + r, b + r):
                    W, _ = simular(montar(k, g_[k][s]["x"]), E)
                    q.append(np.abs(E.R - W)[0].sum(1) * TS)
                lq = np.log(q[0] / q[1])
                ja, jb = g_[a + r][s]["J"], g_[b + r][s]["J"]
                linhas.append([f"{NOMES[a + r]} / {NOMES[b + r]}", s, f"{ja / jb:.3f}", f"{np.exp(lq.mean()):.3f}", str(int((lq < 0).sum()))])
                bruto.append([a, r or "_1", s, float(ja / jb), float(np.exp(lq.mean())), int((lq < 0).sum())])
    gravar("sementes.csv", ["fuzzy", "rodada", "semente", "razao_J_ajuste", "razao_iae_teste", "ganha_em"], bruto)
    texto.append(md("Cada semente, no ajuste e nos 300 motores", ["Fuzzy / linear", "Semente", "Razão de J no ajuste",
                    "Razão de IAE no teste", "Fuzzy ganha em (de 300)"], linhas))

    # sorteio novo, rodado uma vez depois de todas as decisões: os 300 acima já tinham sido vistos entre as rodadas
    E = sorteio(1000, 4242)
    q = {k: np.abs(E.R - simular(leis[k], E)[0])[0].sum(1) * TS for k in ("mamdani_pub", "pid_pub", "pi_g", "sugeno2_g", "pid_g", "sugeno3_g")}
    linhas = []
    for a, b in (("sugeno3_g", "pid_g"), ("sugeno2_g", "pi_g"), ("sugeno2_g", "pid_g"), ("sugeno3_g", "mamdani_pub"),
                 ("sugeno3_g", "pid_pub"), ("pid_g", "pid_pub"), ("mamdani_pub", "pid_pub")):
        l = np.log(q[a] / q[b])
        lo, hi = np.exp(np.percentile([g.choice(l, len(l)).mean() for _ in range(2000)], [2.5, 97.5]))
        linhas.append([a, b, float(np.exp(l.mean())), float(lo), float(hi), int((l < 0).sum())])
    gravar("confirmacao.csv", ["a", "b", "razao_iae", "ic_inf", "ic_sup", "a_ganha_em"], linhas)
    texto.append(md("Confirmação em 1.000 motores novos", ["Razão de IAE", "Média geométrica (IC 95 %)", "O primeiro ganha em"],
                    [[f"{NOMES[l[0]]} / {NOMES[l[1]]}", f"{l[2]:.3f} ({l[3]:.3f} a {l[4]:.3f})", f"{l[5]} de 1.000"] for l in linhas]))

    texto.append(md("Ms da malha linearizada no repouso", ["Controlador", "Ms"],
                    [[NOMES[k], f"{pico_sensibilidade(leis[k])[0]:.3f}"] for k in ordem]))
    (RES / "resumo.md").write_text("\n".join(texto))
    print("\n".join(texto))


if __name__ == "__main__":
    main()
