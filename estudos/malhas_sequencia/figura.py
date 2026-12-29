"""Figura do teste. Lê series.npz, cadeia.csv e frequencia.csv (gerados por malhas.py)."""
import csv, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
A = pathlib.Path(__file__).resolve().parent
INK, SEC, GRID = "#191919", "#666666", "#e7e7e7"
SEQ = ["#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"]
COR = {"pid": "#257de0", "fuzzy": "#f47230", "fuzzy_ajustado": "#00b894", "pid_forte": "#f2a600"}
NOME = {"pid": "PID do post (e a rede)", "fuzzy": "Fuzzy PI do post",
        "fuzzy_ajustado": "Fuzzy com Ke menor", "pid_forte": "PID com ganho 1,85x"}
MARC = {"pid": "o", "fuzzy": "s", "fuzzy_ajustado": "^", "pid_forte": "D"}
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": SEC, "xtick.color": SEC,
                     "ytick.color": SEC, "axes.edgecolor": "#c2c2c2", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .7})
s = np.load(A / "series.npz")
R = [d for d in csv.DictReader(open(A / "cadeia.csv")) if d["modo"] == "velocidade" and d["ruido"] == "0" and d["disturbio"] == "degrau"]
F = [d for d in csv.DictReader(open(A / "frequencia.csv")) if d["modo"] == "velocidade" and d["malha"] == "2"]
virg = lambda v, _=None: f"{v:g}".replace(".", ",")
REF = 0.7992007992007991
fig, ax = plt.subplots(2, 2, figsize=(11.5, 8.2), dpi=170, facecolor="white")
for a, c, t in ((ax[0, 0], "pid", "PID do post, igual na rede neural"), (ax[0, 1], "fuzzy", "Fuzzy PI do post")):
    W = s[f"{c}|velocidade"] / REF * 100
    x = np.arange(len(W)) * .01
    for j in range(8):
        a.plot(x, W[:, j], color=SEQ[j], lw=2 if j in (0, 7) else 1.2)
    a.set(xlim=(0, 8), ylim=(-7.2, 7.2), xlabel="tempo depois da carga (s)", ylabel="desvio da velocidade (%)")
    a.set_title(t, loc="left", fontsize=11, fontweight="bold")
    a.legend([Line2D([], [], color=SEQ[j], lw=2) for j in (0, 3, 7)], ["malha 1", "malha 4", "malha 8"], frameon=False, loc="upper right", ncol=3, labelcolor=SEC)
a = ax[1, 0]
for c in ("pid", "pid_forte", "fuzzy_ajustado", "fuzzy"):
    y = [float(d["pico_pct"]) for d in R if d["controlador"] == c]
    a.plot(range(1, 9), y, color=COR[c], lw=2, marker=MARC[c], ms=6, label=NOME[c])
    if c in ("pid", "fuzzy"):
        a.annotate(virg(round(y[-1], 1)) + " %", (8, y[-1]), xytext=(8, -3), textcoords="offset points", color=INK)
a.set(xlabel="malha na sequência", ylabel="maior desvio (%)", ylim=(0, 7), xlim=(.8, 8.7))
a.set_title("Maior desvio em cada malha", loc="left", fontsize=11, fontweight="bold")
a.legend(frameon=False, labelcolor=SEC, loc="lower left", fontsize=9)
a = ax[1, 1]
for c in ("pid", "pid_forte", "fuzzy_ajustado", "fuzzy"):
    q = [d for d in F if d["controlador"] == c]
    a.semilogx([float(d["f_Hz"]) for d in q], [float(d["ganho"]) for d in q], color=COR[c], lw=2, marker=MARC[c], ms=4, label=NOME[c])
a.axhline(1, color=INK, lw=1, ls=":")
a.text(3, 1.02, "acima de 1, cresce", ha="right", color=INK, fontsize=9)
a.set(xlabel="frequência do distúrbio (Hz)", ylabel="saída ÷ entrada de uma malha", ylim=(0, 1.35))
a.set_xticks([.05, .1, .3, 1, 3]); a.xaxis.set_major_formatter(virg); a.xaxis.set_minor_formatter(lambda *_: "")
a.yaxis.set_major_formatter(virg)
a.set_title("Quanto uma malha repassa para a próxima", loc="left", fontsize=11, fontweight="bold")
a.legend(frameon=False, labelcolor=SEC, loc="lower left", fontsize=9)
fig.suptitle("Oito motores em sequência, com um degrau de carga só no primeiro", x=.01, ha="left", fontsize=14, fontweight="bold")
fig.text(.01, .008, "Simulação, modelo didático CTMS, sem ruído de medição. Cada motor segue a velocidade medida do anterior.", color=SEC, fontsize=9)
fig.tight_layout(rect=(0, .025, 1, .98))
fig.savefig(A / "malhas.png")
