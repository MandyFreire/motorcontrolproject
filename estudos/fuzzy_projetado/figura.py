"""respostas.png e referencias.png, a partir dos ganhos e dos CSVs."""
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from comparar import NOMES, carregar
from leis import TS, WMAX, simular
from sintonia import RES, ensaios

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999",
                     "text.color": "#191919", "axes.labelcolor": "#555", "xtick.color": "#555", "ytick.color": "#555"})
COR = {"mamdani_pub": "#f47230", "pid_pub": "#8a8a8a", "pid": "#257de0", "sugeno3": "#00b894"}
TRACO = {"sugeno3": (0, (4, 2))}
COR |= {k + "_v": COR[k] for k in ("pid", "sugeno3")}
COR |= {k + "_g": COR[k] for k in ("pid", "sugeno3")}
TRACO["sugeno3_g"] = TRACO["sugeno3"]
leis = carregar()

E = ensaios([2 / 3], [900], sigma=0.0)
t = np.arange(E.N) * TS
fig, ax = plt.subplots(2, 2, figsize=(11, 6.4), sharex="col", height_ratios=[2, 1])
for k in ("mamdani_pub", "pid_pub", "pid_g", "sugeno3_g"):
    W, U = simular(leis[k], E)
    y = W[0, 0] / E.R[0, 0] * 100
    for c, (a, b) in enumerate(((0, 1.6), (2.9, 4.2))):
        m = (t >= a) & (t <= b)
        ax[0, c].plot(t[m], y[m], color=COR[k], ls=TRACO.get(k, "-"), lw=2, label=NOMES[k])
        ax[1, c].plot(t[m], U[0, 0, m], color=COR[k], ls=TRACO.get(k, "-"), lw=1.6)
ax[0, 0].set(title="Degrau de referência", ylabel="velocidade (% da referência)", ylim=(0, 108))
ax[0, 1].set(title="Entra a carga em 3 s", ylim=(93, 101.5))
ax[1, 0].set(ylabel="tensão (V)", xlabel="tempo (s)")
ax[1, 1].set(xlabel="tempo (s)", ylim=(7.5, 10.2))
for a in ax.flat:
    a.grid(color="#e6e6e6", lw=0.7)
ax[0, 0].legend(frameon=False, loc="lower right")
fig.suptitle("Simulação sem ruído, referência de 67 % da velocidade máxima", fontsize=10, color="#555")
fig.tight_layout()
fig.savefig(RES.parent / "respostas.png", dpi=170, metadata={"Software": None})

d = list(csv.DictReader(open(RES / "referencias.csv")))
x = [float(l["fracao"]) * 100 for l in d]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for a, suf, tit in ((ax[0], "", "1ª rodada: ajuste em 30, 67 e 90 %, regras livres"),
                    (ax[1], "_g", "3ª rodada: 48 ensaios variados, regras coerentes")):
    a.axhline(1, color="#8a8a8a", lw=1.5)
    for k in ("pid", "sugeno3"):
        a.plot(x, [float(l[k + suf]) for l in d], color=COR[k], ls=TRACO.get(k, "-"), lw=2, marker="o", ms=6, label=NOMES[k])
    a.set(yscale="log", title=tit, xlabel="referência (% da velocidade máxima)")
    a.set_yticks([0.5, 1, 2, 5, 10], ["0,5", "1", "2", "5", "10"])
    a.minorticks_off()
    a.grid(axis="y", color="#e6e6e6", lw=0.7)
ax[0].text(90, 1.04, "PID publicado = 1", ha="right", color="#555", fontsize=9)
ax[0].set_ylabel("J, escala logarítmica (menor é melhor)")
ax[0].legend(frameon=False)
fig.tight_layout()
fig.savefig(RES.parent / "referencias.png", dpi=170, metadata={"Software": None})
