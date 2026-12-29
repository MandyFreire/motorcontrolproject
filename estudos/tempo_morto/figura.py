"""Figuras da nota. Lê resultados/ e simula o que falta. Uso: python figura.py"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from comparar import G, NOMES, RES, controlador
from sintonia import AQUI, ATRASOS

import numpy as np

from forno import Forno
from forno_atraso import simular

INK, SEC, GRID = "#191919", "#666666", "#e7e7e7"
COR = dict(zip(NOMES, ("#8c8c8c", "#d6336c", "#257de0", "#00b894", "#f47230", "#8a4fd3")))
TRACO = dict(zip(NOMES, ("-.", (0, (1, 1.2)), "-", "--", "-", (0, (5, 1.5)))))
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": SEC, "xtick.color": SEC,
                     "ytick.color": SEC, "axes.edgecolor": "#c2c2c2", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .7})
virg = plt.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))


def titulo(a, t):
    a.set_title(t, loc="left", fontsize=11, fontweight="bold")


def salvar(fig, nome, **kw):
    fig.tight_layout(**kw)
    fig.savefig(AQUI / nome, metadata={"Software": None})
    plt.close(fig)


def respostas():
    s = np.load(RES / "series.npz")
    velho, smith_velho, pid, spi, spid, _ = NOMES
    fig, ax = plt.subplots(2, 2, figsize=(11.5, 8.4), dpi=170)
    a = ax[0, 0]
    for L, cor in ((30, "#9ec5f4"), (60, "#257de0"), (120, "#103f73")):
        y = s[f"degrau|{L}|{velho}"][:, 0]
        a.plot(np.arange(len(y)) * 5, y, color=cor, lw=2, label=f"atraso de {L} s")
    a.legend(frameon=False, labelcolor=SEC, ncol=3, loc="lower right", fontsize=9)
    a.set(xlim=(0, 3400), ylim=(460, 730))
    titulo(a, "PID ajustado sem tempo morto, com o atraso crescendo")
    for a, ch, nomes in ((ax[0, 1], "degrau", (smith_velho, pid, spid)), (ax[1, 0], "porta", (smith_velho, pid, spid))):
        for n in nomes:
            y = s[f"{ch}|240|{n}"][:, 0]
            a.plot(np.arange(len(y)) * 5, y, color=COR[n], ls=TRACO[n], lw=2, label=n)
        a.set(xlim=(0, 4000))
    titulo(ax[0, 1], "Atraso de 240 s, 500 para 600 °C")
    titulo(ax[1, 0], "Atraso de 240 s, porta entreaberta a 550 °C")
    a = ax[1, 1]
    for n in (smith_velho, pid, spid):
        X, sm = controlador(n, 960)
        y = simular(Forno(), X, 1056, 600.0, 500.0, 16000, sm)[0][::5, 0]
        a.plot(np.arange(len(y)) * 5, y, color=COR[n], ls=TRACO[n], lw=2)
    a.set(xlim=(0, 16000))
    titulo(a, "O modelo diz 960 s e o atraso real é 1.056 s (+10 %)")
    for a in ax.flat:
        a.set(xlabel="tempo (s)", ylabel="temperatura da carga (°C)")
    h, l = ax[0, 1].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, ncol=3, loc="lower center", labelcolor=SEC)
    salvar(fig, "respostas.png", rect=(0, .035, 1, 1))


def troca():
    S = [d for d in json.loads((RES / "sensibilidade.json").read_text()) if d["tipo"] == "robustez"]
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=170)
    a = ax[0]
    for n in ("PID", "Smith + PI", "Smith + PID"):
        a.plot(ATRASOS, [G[L, n]["J"] for L in ATRASOS], color=COR[n], ls=TRACO[n], marker="o", ms=5, lw=2, label=n)
    a.set(xscale="log", ylim=(0.8, 1.8), xlabel="tempo morto (s)", ylabel="critério J (menor é melhor)")
    a.set_xticks(ATRASOS, [str(L) for L in ATRASOS])
    a.minorticks_off()
    a.yaxis.set_major_formatter(virg)
    a.legend(frameon=False, labelcolor=SEC)
    titulo(a, "Mesma robustez (Mst até 1,6): ganho pequeno")
    a = ax[1]
    for n in ("PID", "Smith + PID"):
        P = [d for d in S if d["L"] == 960 and d["lei"] == n]
        a.plot([d["J"] for d in P], [100 * min(d["margem_mais"], 3) for d in P], color=COR[n], marker="o", ms=5, lw=2, label=n)
    for d in S:
        if d["L"] == 960 and d["lei"] == "Smith + PID" and d["Mst_max"] in (1.4, 1.6, 1.8, 2.0):
            a.annotate("Mst " + f"{d['Mst_max']}".replace(".", ","), (d["J"], 100 * d["margem_mais"]), xytext=(-8, 6), ha="right",
                       textcoords="offset points", color=SEC, fontsize=9)
    a.set(ylim=(0, 300), xlim=(0.6, 1.5), xlabel="critério J (menor é melhor)", ylabel="aumento de atraso que a malha aguenta (%)")
    a.xaxis.set_major_formatter(virg)
    a.legend(frameon=False, labelcolor=SEC, loc="lower right")
    titulo(a, "Atraso de 960 s: o Smith rápido perde a margem")
    salvar(fig, "troca.png")


if __name__ == "__main__":
    respostas()
    troca()
