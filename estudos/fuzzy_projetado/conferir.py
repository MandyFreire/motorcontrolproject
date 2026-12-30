"""Refaz as contas por outro caminho. Termina em "Tudo conferido." ou para com erro.

O segundo caminho não usa leis.py: as leis foram reescritas aqui, uma amostra por vez, e o fuzzy
calcula as 25 ou 75 regras uma a uma, com o produto e a média ponderada da definição de Sugeno.
"""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

import comparar
import sensibilidade
from leis import AMAX, P0, SIGMA, TORQUE, TS, VMAX, WMAX, PIDLinear, PosicaoClamping, Sugeno, pico_sensibilidade, simular
from sintonia import CONJ, NC, TREINO, X_FZ, X_PID, medidas, montar, partes, pi_para_sugeno, tabela_mamdani
from motorlib.controllers import PID, FuzzyPI
from motorlib.plant import DCMotor
from motorlib import tuning

AQUI = Path(__file__).parent
G = json.loads((AQUI / "resultados/ganhos.json").read_text())
n = 0


def ok(nome, dif, lim):
    global n
    n += 1
    print(f"{n:2d}. {nome}: diferença {dif:.2g} (limite {lim:g})")
    if not dif <= lim:
        sys.exit("FALHOU")


def melhor(k):
    return min(G[k].values(), key=lambda r: r["J"])["x"]


# ---------- segundo caminho: regras uma a uma ----------
def pertinencias(x, picos):
    x = min(max(x, picos[0]), picos[-1])
    out = []
    for i, p in enumerate(picos):
        esq = (x - picos[i - 1]) / (p - picos[i - 1]) if i > 0 else 1.0
        dir_ = (picos[i + 1] - x) / (picos[i + 1] - p) if i < len(picos) - 1 else 1.0
        out.append(max(0.0, min(esq, dir_, 1.0)))
    return out


def base_de_regras(x):
    """Lista (i, j, l, constante em volts) escrita a partir da definição, para índices -2..2 e -1..1."""
    pe, pd, ki1, ki2, kp1, kp2 = x[:6]
    dv = dict(zip([(1, -2), (1, -1), (1, 1), (1, 2), (2, -2), (2, -1), (2, 1), (2, 2)], x[6:14]))
    A = {0: 0.0, 1: ki1 * TS * pe, 2: ki2 * TS * WMAX}
    B = {0: 0.0, 1: kp1 * pd, 2: kp2 * WMAX}
    sg = lambda q: (q > 0) - (q < 0)

    def c0(i, j):
        if i < 0:
            return -c0(-i, -j)
        a, b = A[i], sg(j) * B[abs(j)]
        return a + b + (abs(a) + abs(b)) * dv.get((i, j), 0.0)

    kd = x[16:]

    def c(i, j, l):
        if l == 0:
            return c0(i, j)
        if l < 0:
            return -c(-i, -j, 1)
        return c0(i, j) + kd[(i + 2) * 5 + j + 2] * AMAX

    ls = (-1, 0, 1) if len(kd) else (0,)
    return [(i, j, l, c(i, j, l)) for i in range(-2, 3) for j in range(-2, 3) for l in ls]


class Escalar:
    def __init__(self, x, fuzzy):
        self.x, self.fuzzy = x, fuzzy
        self.b, self.Tm = (x[14], x[15]) if fuzzy else (x[3], x[4])
        if fuzzy:
            self.R = base_de_regras(x)
            self.pe, self.pd = [-WMAX, -x[0], 0, x[0], WMAX], [-WMAX, -x[1], 0, x[1], WMAX]
        self.u, self.r1, self.yf, self.d = 0.0, 0.0, None, 0.0

    def update(self, r, y):
        yf1 = y if self.yf is None else self.yf
        self.yf = yf1 + (y - yf1) * TS / (self.Tm + TS)
        dy = self.yf - yf1
        d1, self.d = self.d, (2 * self.d + dy / TS) / 3
        e, d, a = r - self.yf, self.b * (r - self.r1) - dy, d1 - self.d
        self.r1 = r
        if not self.fuzzy:
            du = self.x[1] * TS * e + self.x[0] * d + self.x[2] * a
        else:
            me, md, ma = pertinencias(e, self.pe), pertinencias(d, self.pd), pertinencias(a, [-AMAX, 0, AMAX])
            if len(self.x) == 16:
                ma = [0, 1, 0]
            num = den = 0.0
            for i, j, l, c in self.R:
                w = me[i + 2] * md[j + 2] * ma[l + 1]
                num += w * c
                den += w
            du = num / den
        self.u = min(max(self.u + du, -VMAX), VMAX)
        return self.u


def rodar(ctrl, p, R, T, ruido):
    m, w, W, U = DCMotor(p, TS), 0.0, [], []
    for r, q, v in zip(R, T, ruido):
        u = ctrl.update(r, w + v)
        W.append(w)
        U.append(u)
        w = m.step(u, q)
    return np.array(W), np.array(U)


# 1. fuzzy linear = PI, no papel e em malha fechada
x = np.array([-0.35, 0.02, 0.8])
kp, ki = X_PID[:2]
s = Sugeno(pi_para_sugeno(kp, ki, 1.0, 0.0))
e, d = np.meshgrid(np.linspace(-WMAX, WMAX, 101), np.linspace(-WMAX, WMAX, 101))
ok("Sugeno linear contra Ki*Ts*e + Kp*d, 10.201 pontos (V)",
   np.abs(s.du(e.reshape(1, -1), d.reshape(1, -1), 0) - (ki * TS * e + kp * d).reshape(1, -1)).max(), 1e-12)
# 2. conta da nota
regra = lambda ee, dd: Escalar(pi_para_sugeno(13.4, 27.4, 1, 0), True)
r = regra(0, 0)
me, md = pertinencias(0.04, r.pe), pertinencias(-0.02, r.pd)
ok("exemplo da seção 3.3 contra a conta à mão (V)",
   abs(sum(me[i + 2] * md[j + 2] * c for i, j, _, c in r.R) - (-0.25704)), 5e-6)
# 3. leis em lote contra motorlib
E = TREINO
dif = 0
WP, WF = (simular(q, E)[0][0] for q in (PosicaoClamping(X_PID), montar("mamdani", X_FZ)))
for s_ in range(E.S):
    c = PID(*X_PID, TS, -VMAX, VMAX)
    c.reset()
    W, U = rodar(c, P0, E.R[s_], E.T[s_], E.ruido[s_])
    dif = max(dif, np.abs(W - WP[s_]).max())
    f = FuzzyPI(tabela_mamdani(), np.linspace(-1, 1, 21), *X_FZ, -VMAX, VMAX)
    f.reset()
    W, U = rodar(f, P0, E.R[s_], E.T[s_], E.ruido[s_])
    dif = max(dif, np.abs(W - WF[s_]).max())
ok("PID e fuzzy publicados, em lote contra motorlib (rad/s)", dif, 1e-10)
# 4. leis ajustadas contra as regras uma a uma
dif = 0
for k in ("pi", "pid", "sugeno2", "sugeno3", "pi_v", "pid_v", "sugeno2_v", "sugeno3_v", "pi_g", "pid_g", "sugeno2_g", "sugeno3_g"):
    W, U = simular(montar(k, melhor(k)), E)
    for s_ in range(0, E.S, 2):
        w, u = rodar(Escalar(melhor(k), k.startswith("sugeno")), P0, E.R[s_], E.T[s_], E.ruido[s_])
        dif = max(dif, np.abs(u - U[0, s_]).max())
ok("tensão dos controladores ajustados, regra por regra (V)", dif, 1e-9)
# 5. motor contra integrador contínuo
w, u = rodar(Escalar(melhor("sugeno2"), True), P0, E.R[2], E.T[2], E.ruido[2])
z = np.zeros(2)
dif = 0
for k in range(400):
    dif = max(dif, abs(z[0] - w[k]))
    f = lambda t, q: [(P0.K * q[1] - P0.b * q[0] - E.T[2, k]) / P0.J, (u[k] - P0.R * q[1] - P0.K * q[0]) / P0.L]
    z = solve_ivp(f, (0, TS), z, method="DOP853", rtol=1e-10, atol=1e-12).y[:, -1]
ok("motor contra integrador DOP853 (rad/s)", dif, 1e-8)
# 6. J gravado
dif = 0
for k in G:
    for v in [min(G[k].values(), key=lambda r: r["J"])]:
        ens, base = CONJ[partes(k)[1]]
        m = medidas(montar(k, v["x"]), ens)
        j = 0.5 * ((m["iae_ref"] / base["iae_ref"]).mean() + (m["iae_carga"] / base["iae_carga"]).mean())
        dif = max(dif, abs(j - v["J"]))
ok("J da melhor semente de cada um, sem as penalidades", dif, 2e-3)
# 7. restrições
fora = 0
for k in ("pid_repo", "pi", "pid", "sugeno2", "sugeno3", "pi_v", "pid_v", "sugeno2_v", "sugeno3_v", "pi_g", "pid_g", "sugeno2_g", "sugeno3_g"):
    lei = montar(k, melhor(k))
    ens, base = CONJ[partes(k)[1]]
    m = medidas(lei, ens)
    fora = max(fora, m["os"].max() - 5, m["tv"].mean() / base["tv"].mean() - 1, pico_sensibilidade(lei)[0] - 1.6)
ok("maior violação dos limites", max(fora, 0), 1e-3)
inv = 0
for k in ("sugeno2_v", "sugeno3_v", "sugeno2_g", "sugeno3_g"):
    c = {(i, j, l): v for i, j, l, v in base_de_regras(melhor(k))}
    inv += sum(v > c.get(q, np.inf) + 1e-9 for (i, j, l), v in c.items() for q in ((i + 1, j, l), (i, j + 1, l), (i, j, l + 1)))
ok("regras invertidas nos quatro fuzzy da 2ª e da 3ª rodada", inv, 0)
# 8. ação integral: em regime, a carga pede dV = R*T/K, sem erro
W, U = simular(montar("sugeno3_g", melhor("sugeno3_g")), comparar.ensaios([2 / 3], [1], sigma=0.0))
ok("tensão extra em regime com carga contra R*T/K = 0,6 V", abs(U[0, 0, -1] - U[0, 0, NC - 1] - P0.R * TORQUE / P0.K), 5e-3)
# 9. critério do repositório
c1 = sensibilidade.custo_repo(PosicaoClamping(X_PID))[0]
c2 = sensibilidade.custo_repo(montar("mamdani", X_FZ))[0]
p = json.loads((AQUI.parents[1] / "results/ctms/ganhos.json").read_text())
ok("critério do repositório contra o custo publicado", max(abs(c1 - p["pid"]["custo"]), abs(c2 - p["fuzzy"]["custo"])), 1e-9)
# 10. CSV dos 300 motores
S = comparar.sorteio()
with open(AQUI / "resultados/motores.csv") as f:
    linhas = list(csv.DictReader(f))
dif = 0
for i in range(0, 300, 20):
    for k in ("pid_g", "sugeno2_g", "sugeno3_g"):
        w, _ = rodar(Escalar(melhor(k), k != "pid_g"), S.motores[i], S.R[i], S.T[i], S.ruido[i])
        dif = max(dif, abs(np.abs(S.R[i] - w).sum() * TS / float(linhas[i][f"iae_{k}"]) - 1))
ok("IAE de 15 dos 300 motores contra o CSV (relativo)", dif, 1e-5)
# 11. firmware em C, em float
if shutil.which("gcc"):
    fonte = """#include <stdio.h>
#include <stdlib.h>
#include "leis.h"
int main(int c, char **v) { Estado s = {0}; float (*f)(Estado *, float, float) = v[1][0] == '1' ? pid_inc : v[1][0] == '2' ? sugeno2 : sugeno3;
  float r, y; while (scanf("%f %f", &r, &y) == 2) printf("%.9g\\n", f(&s, r, y)); return 0; }"""
    dif = 0
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "m.c").write_text(fonte)
        subprocess.run(["gcc", "-O2", "-I", str(AQUI / "custo_uno"), "-o", f"{t}/m", f"{t}/m.c", "-lm"], check=True)
        for q, k in (("1", "pid_g"), ("2", "sugeno2_g"), ("3", "sugeno3_g")):
            W, U = simular(montar(k, melhor(k)), E)
            ent = "\n".join(f"{r:.9g} {y:.9g}" for r, y in zip(E.R[2], W[0, 2] + E.ruido[2]))
            sai = subprocess.run([f"{t}/m", q], input=ent, capture_output=True, text=True, check=True).stdout
            dif = max(dif, np.abs(np.array(sai.split(), float) - U[0, 2]).max())
    ok("código C em float contra Python (V)", dif, 5e-3)
print("Tudo conferido.")
