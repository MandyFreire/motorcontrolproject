"""aprendizado.png e respostas.png, a partir das políticas gravadas."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from rede import AQUI, RES, simular
from testar import carregar_tudo
from leis import P0, TORQUE, TS, WMAX, Ensaios

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999",
                     "text.color": "#191919", "axes.labelcolor": "#555", "xtick.color": "#555", "ytick.color": "#555"})
AZUL, LARANJA, VERDE, CINZA = "#257de0", "#f47230", "#00b894", "#8a8a8a"
virg = lambda v: f"{v:g}".replace(".", ",")
L, pol = carregar_tudo()

fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
ys = [0.7, 1, 2, 5, 10, 100, 1000]
for a, ni, rod, tit in ((ax[0], "3", "2", "3 entradas, as da rede publicada (2ª rodada)"), (ax[1], "4", "3", "4 entradas, as do PID completo (3ª rodada)")):
    for modo, cor, nome in (("zero", LARANJA, "do zero"), ("clone", AZUL, "a partir do clone")):
        for i, r in enumerate(pol[f"rede{ni}_{modo}{rod}"].values()):
            t, c = np.array(r["curva"]).T
            a.plot(t, np.minimum.accumulate(c), color=cor, lw=1.6, alpha=0.85, label=nome if i == 0 else None)
    ref = min(r["J"] for r in pol[f"pid{ni}_cma2"].values())
    a.axhline(ref, color=CINZA, lw=1.6, ls=(0, (4, 2)), label="PID de mesmas entradas, ótimo")
    a.set(yscale="log", title=tit, xlabel="iterações de treino", ylim=(0.65, 2000))
    a.set_yticks(ys, [virg(v) for v in ys])
    a.minorticks_off()
    a.grid(axis="y", color="#e6e6e6", lw=0.7)
ax[0].set_ylabel("menor custo até ali, escala logarítmica")
ax[0].legend(frameon=False)
fig.suptitle("Simulação, três sementes por caso", fontsize=10, color="#555")
fig.tight_layout()
fig.savefig(AQUI / "aprendizado.png", dpi=170, metadata={"Software": None})

n = 1000
t = np.arange(n) * TS
R = np.select([t < 2.5, t < 7.5], [0.4, 0.8], 0.4) * WMAX
Tq = np.where((t >= 5) & (t < 9), 1.0, 0.0) * TORQUE
E = Ensaios([P0], R[None], Tq[None], [900], sigma=0.0)
fig, ax = plt.subplots(3, 1, figsize=(11, 7.4), sharex=True, height_ratios=[2, 1.4, 1.2])
for k, cor, tr, nome in (("rede_pub", CINZA, "-", "clone publicado"), ("pid4_cma2", VERDE, "-", "PID completo"), ("rede4_clone3", AZUL, (0, (4, 2)), "rede completa, clone + reforço")):
    W, U = (q[0, 0] for q in simular(L[k], E))
    ax[0].plot(t, W / WMAX * 100, color=cor, ls=tr, lw=2, label=nome)
    ax[1].plot(t, (W - R) / WMAX * 100, color=cor, ls=tr, lw=1.8)
    ax[2].plot(t, U, color=cor, ls=tr, lw=1.6)
ax[0].plot(t, R / WMAX * 100, color="#bbb", lw=1)
ax[0].set(ylabel="velocidade (% da máxima)", title="Simulação sem ruído: sobe, entra carga em 5 s, desce, sai a carga em 9 s")
ax[1].set(ylabel="velocidade − alvo (%)", ylim=(-6, 6))
ax[2].set(ylabel="tensão (V)", xlabel="tempo (s)")
for a in ax:
    a.grid(color="#e6e6e6", lw=0.7)
ax[0].legend(frameon=False, loc="lower center", ncol=3)
fig.tight_layout()
fig.savefig(AQUI / "respostas.png", dpi=170, metadata={"Software": None})
