"""Figura 2 da nota: clones do MPC, resposta no tempo e fração de redes com salto."""
import os; os.environ["OMP_NUM_THREADS"] = "1"
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from clones_mpc import *
AZ, LA, CZ, TX = "#1f5fa8", "#c8501e", "#666666", "#222222"
lei = Lei(MotorParams()); X, y, ep = coletar_mpc(lei, "trava", 0); f = mapa([treinar_mpc(X, y, ep, s)[0] for s in range(20)])
Y0, C0, _ = simular_mpc(lei, lei.u, 1, lei.r0); Y, C, U = simular_mpc(lei, f, 20, lei.r0); d = dist(Y, Y0, lei.r0); s = int(np.argsort(d)[len(d) // 2])
print("distâncias", np.round(np.sort(d), 2), "semente", s, d[s], "congelou", C0.sum(), C[:, s].sum())
L = [r for a in ("0_10", "10_20") for r in csv.DictReader(open(f"resultados/mpc_{a}.csv")) if r["cenario"] == "nominal"]
nomes = [("atual", "Trava em 12 V"), ("cobertura", "Trava e mais dados"), ("tolerancia", "Trava a 0,05 V do limite"), ("observador", "Observador de carga"), ("linear", "Regressão linear")]
v = [100 * sum(int(r["saltos"]) for r in L if r["variante"] == k) / sum(int(r["n"]) for r in L if r["variante"] == k) for k, _ in nomes]
fig, a = plt.subplots(1, 2, figsize=(10, 3.8), dpi=150); t = np.arange(len(Y)) * TS
a[0].axhline(100, color=CZ, lw=1, ls=":"); a[0].plot(t, Y0 / lei.r0 * 100, color=AZ, lw=2, label="MPC"); a[0].plot(t, Y[:, s] / lei.r0 * 100, color=LA, lw=2, ls="--", label="Rede com distância mediana")
a[0].set_xlim(0, 3); a[0].set_xlabel("tempo (s)"); a[0].set_ylabel("velocidade (% da referência)"); a[0].set_title("Resposta ao degrau no motor original", fontsize=11); a[0].legend(fontsize=8.5, loc="lower right", frameon=False)
b = a[1].barh([n for _, n in nomes][::-1], v[::-1], color=AZ, height=.5)
for r, x in zip(b, v[::-1]): a[1].text(x + 1.5, r.get_y() + r.get_height() / 2, f"{x:.2f} %".replace(".", ",") if 0 < x < 1 else f"{x:.0f} %", va="center", fontsize=9, color=TX)
a[1].set_xlim(0, 110); a[1].set_xlabel("clones com salto (%), 20 motores"); a[1].set_title("Saltos por forma de tratar o integrador", fontsize=11)
for x in a: x.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig("figura2.png")
