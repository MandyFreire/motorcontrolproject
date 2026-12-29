"""Figuras da nota. Lê resultados/series.npz (comparar.py) e o modelo. Uso: python figura.py"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from controle import TS
from forno import K0, Forno, limite_estabilidade
from sintonia import AQUI

INK, SEC, GRID = "#191919", "#666666", "#e7e7e7"
COR = {"PID fixo": "#257de0", "PID por tabela": "#f47230", "Fuzzy no erro": "#00b894",
       "Fuzzy no erro e na temperatura": "#8a4fd3", "PID sintonizado a frio": "#8c8c8c"}
TRACO = {"PID fixo": "-", "PID por tabela": "-", "Fuzzy no erro": "--",
         "Fuzzy no erro e na temperatura": (0, (1, 1.2)), "PID sintonizado a frio": "-."}
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": SEC, "xtick.color": SEC,
                     "ytick.color": SEC, "axes.edgecolor": "#c2c2c2", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .7})
virg = plt.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))


def titulo(a, t):
    a.set_title(t, loc="left", fontsize=11, fontweight="bold")


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(AQUI / nome, metadata={"Software": None})
    plt.close(fig)


def planta():
    f, C = Forno(), np.arange(100, 951, 10)
    M = [f.modelo_local(c + K0) for c in C]
    KT = [limite_estabilidade(m, TS) for m in M]
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.2), dpi=170)
    for v, cor, nome in (([m["t1"] for m in M], "#257de0", "τ1, carga"),
                         ([m["t2"] for m in M], "#f47230", "τ2, resistência")):
        ax[0].plot(C, v, color=cor, lw=2)
        ax[0].annotate(nome, (C[-1], v[-1]), xytext=(6, -3), textcoords="offset points", color=INK)
    ax[0].set(yscale="log", ylim=(10, 6000), xlim=(100, 1130), xlabel="temperatura (°C)", ylabel="constante de tempo (s)")
    ax[0].yaxis.set_major_formatter(virg)
    ax[0].set_xticks(range(100, 1000, 200))
    titulo(ax[0], "As constantes de tempo encurtam com o calor")
    ref = f.modelo_local(550 + K0), limite_estabilidade(f.modelo_local(550 + K0), TS)
    for v, cor, nome, dy in (([m["k"] / ref[0]["k"] for m in M], "#257de0", "ganho k", -3),
                             ([m["k"] / m["t1"] / (ref[0]["k"] / ref[0]["t1"]) for m in M], "#f47230", "k/τ1", -5),
                             ([q[0] / ref[1][0] for q in KT], "#00b894", "ganho limite Ku", 0)):
        ax[1].plot(C, v, color=cor, lw=2)
        ax[1].annotate(nome, (C[-1], v[-1]), xytext=(6, dy), textcoords="offset points", color=INK)
    ax[1].set(yscale="log", ylim=(.2, 8), xlim=(100, 1130), xlabel="temperatura (°C)", ylabel="valor / valor em 550 °C")
    ax[1].yaxis.set_major_formatter(virg)
    ax[1].set_yticks([.25, .5, 1, 2, 4])
    ax[1].minorticks_off()
    ax[1].set_xticks(range(100, 1000, 200))
    titulo(ax[1], "O ganho cai, mas k/τ1 quase não muda")
    salvar(fig, "planta.png")


def respostas():
    s = np.load(AQUI / "resultados" / "series.npz")
    fig, ax = plt.subplots(2, 2, figsize=(11.5, 8.4), dpi=170)
    quatro = list(COR)[:4]
    for a, chave, lim, t, nomes in (
            (ax[0, 0], "degrau|200|300", (0, 2000), "Frio, 200 para 300 °C", quatro),
            (ax[0, 1], "degrau|800|900", (0, 2000), "Quente, 800 para 900 °C", quatro),
            (ax[1, 0], "degrau|500|900", (0, 4000), "Salto grande, 500 para 900 °C", ["PID sintonizado a frio"] + quatro),
            (ax[1, 1], "pert|porta|900", (0, 2000), "Porta entreaberta a 900 °C, perda 30 % maior", quatro)):
        for n in nomes:
            y = s[f"{chave}|{n}"][:, 0]
            a.plot(np.arange(len(y)) * 5, y, color=COR[n], ls=TRACO[n], lw=2, label=n)
        a.set(xlim=lim, xlabel="tempo (s)", ylabel="temperatura da carga (°C)")
        a.yaxis.set_major_formatter(virg)
        titulo(a, t)
    ax[0, 0].set_ylim(195, 312)
    ax[0, 1].set_ylim(795, 912)
    ax[1, 0].set_ylim(490, 920)
    h, l = ax[1, 0].get_legend_handles_labels()
    ordem = [1, 2, 3, 4, 0]
    fig.legend([h[i] for i in ordem], [l[i] for i in ordem], frameon=False, ncol=5, loc="lower center", labelcolor=SEC, fontsize=9)
    fig.tight_layout(rect=(0, .035, 1, 1))
    fig.savefig(AQUI / "respostas.png", metadata={"Software": None})
    plt.close(fig)


if __name__ == "__main__":
    planta()
    respostas()
