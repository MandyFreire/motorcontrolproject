"""Auditoria: refaz cada conta importante por um caminho que não usa o código que a gerou.

Uso: python conferir.py. Termina com erro se alguma verificação falhar. Cerca de 1 min.
Os números de cada verificação são os citados na nota, seção 9.
"""
import csv
import json
import math
import shutil
import subprocess
import tempfile

import numpy as np
from scipy.integrate import solve_ivp

from controle import PONTOS, TF, TS, fuzzy_T, interp, simc
from forno import K0, Forno, limite_estabilidade
from simular import iae_minimo, simular
from sintonia import AQUI, controladores

f = Forno()
g = json.loads((AQUI / "resultados" / "ganhos.json").read_text())
ruins = 0


def ok(nome, valor, limite, unidade=""):
    global ruins
    passou = valor <= limite
    ruins += not passou
    print(f"{'ok   ' if passou else 'FALHA'} {nome}: {valor:.3g} {unidade} (limite {limite:g})")


# 1. Equilíbrio: a derivada tem de ser zero.
ok("1. equilíbrio, maior dT/dt", max(max(abs(d) for d in f.derivadas(f.equilibrio(c + K0)[0], c + K0, c + K0,
                                    f.equilibrio(c + K0)[1])) for c in range(100, 951, 50)), 1e-9, "K/s")

# 2. Linearização: polos da fórmula contra autovalores do jacobiano por diferenças finitas,
#    e ganho estático contra dois equilíbrios vizinhos.
pior_p = pior_k = 0
for c in range(100, 951, 50):
    T = c + K0
    Te, u = f.equilibrio(T)
    x0, h = np.array([Te, T, T]), 1e-3
    F = lambda x: np.array(f.derivadas(*x, u))
    A = np.array([(F(x0 + h * v) - F(x0 - h * v)) / (2 * h) for v in np.eye(3)]).T
    lam = np.sort(-1 / np.linalg.eigvals(A).real)
    m = f.modelo_local(T)
    pior_p = max(pior_p, np.max(np.abs(lam / np.sort([m["t1"], m["t2"], m["tm"]]) - 1)))
    k = 0.02 / (f.equilibrio(T + 0.01)[1] - f.equilibrio(T - 0.01)[1])
    pior_k = max(pior_k, abs(k / m["k"] - 1))
ok("2a. constantes de tempo x autovalores numéricos", pior_p, 1e-5, "relativo")
ok("2b. ganho estático x equilíbrios vizinhos", pior_k, 1e-5, "relativo")

# 3. Ku e Tu: com o ganho Ku, a malha 1 + Ku*G*exp(-sh/2) tem raiz em s = j*2*pi/Tu.
pior = 0
for c in PONTOS:
    m = f.modelo_local(c + K0)
    Ku, Tu = limite_estabilidade(m, TS)
    s = 2j * math.pi / Tu
    G = m["k"] / ((m["t1"] * s + 1) * (m["t2"] * s + 1) * (m["tm"] * s + 1)) * np.exp(-s * TS / 2)
    pior = max(pior, abs(1 + Ku * G))
ok("3. Ku e Tu, resíduo de 1 + Ku*G", pior, 1e-9)

# 4. SIMC à mão em 550 °C (nota, seção 5.1) contra a função.
m = f.modelo_local(550 + K0)
tc, th, t2 = 60.0, 5.5, m["t2"] + 5
Kc = m["t1"] / (m["k"] * (tc + th))
tI = min(m["t1"], 4 * (tc + th))
ok("4. SIMC refeito", max(abs(a / b - 1) for a, b in zip(simc(m, tc), (Kc * (1 + t2 / tI), Kc / tI, Kc * t2))), 1e-12)

# 5. Fuzzy na temperatura = tabela interpolada.
x = np.array(g["pid_tabela"]["x"]).reshape(3, 3)
y = np.linspace(0, 1100, 5001)
fz = fuzzy_T(*x)(0, 0, y)
ok("5. fuzzy na temperatura x tabela", max(np.max(np.abs(a / interp(y, PONTOS, b) - 1)) for a, b in zip(fz, x)), 1e-12, "relativo")


# 6. Simulação refeita com outro integrador (solve_ivp, tolerância 1e-10), com o balanço de
#    energia e o PID escritos de novo, em escalares e com os números da nota, seção 3.
def forno_a_mao(z, u):
    troca = 5.670374e-8 * 0.035 * (z[0] ** 4 - z[1] ** 4)
    perda = 0.6 * (z[1] - 298.15) + 5.670374e-8 * 0.048 * (z[1] ** 4 - 298.15 ** 4)
    return [(8000 * u - troca) / 700, (troca - perda) / 4500, (z[1] - z[2]) / 10]


def refazer(ganhos, T0, r, n):
    T = T0 + K0
    Te, u0 = f.equilibrio(T)
    x, I, d, ya, Ts = np.array([Te, T, T]), u0, 0.0, None, []
    for _ in range(n):
        Ts.append(x[1] - K0)
        med = x[2] - K0
        ya = med if ya is None else ya
        d = (TF * d + (med - ya)) / (TF + TS)
        ya, e = med, r - med
        Kp, Ki, Kd = (float(v) for v in ganhos(np.float64(e), np.float64(-d), np.float64(med)))
        v = Kp * e + I + Ki * e * TS - Kd * d
        if not ((v > 1 and e > 0) or (v < 0 and e < 0)):
            I += Ki * e * TS
        u = min(1.0, max(0.0, Kp * e + I - Kd * d))
        x = solve_ivp(lambda t, z: forno_a_mao(z, u), (0, TS), x, method="DOP853", rtol=1e-10, atol=1e-8).y[:, -1]
    return np.array(Ts)


pior = 0
for nome, c in controladores(g).items():
    for a, b in ((200, 300), (500, 900)):
        s = simular(f, c, np.full(700, float(b)), a, 700)
        pior = max(pior, np.max(np.abs(s["T"][:, 0] - refazer(c, a, b, 700))))
ok("6. simulação x outro integrador", pior, 1e-3, "°C")

# 7. Balanço de energia num degrau: o que entrou menos o que saiu é o que ficou guardado.
r = solve_ivp(lambda t, z: [*f.derivadas(z[0], z[1], z[2], 1.0), f.Pmax, f.q_perda(z[1])], (0, 300),
              [*(lambda T: (f.equilibrio(T)[0], T, T))(500 + K0), 0, 0], rtol=1e-10, atol=1e-6)
z = r.y[:, -1]
guard = f.Ce * (z[0] - r.y[0, 0]) + f.C * (z[1] - r.y[1, 0])
ok("7. balanço de energia", abs(guard / (z[3] - z[4]) - 1), 1e-6, "relativo")

# 8. IAE mínimo: nenhum ensaio de subida pode ficar abaixo dele.
D = list(csv.DictReader(open(AQUI / "resultados" / "degraus.csv", encoding="utf-8")))
rel = [float(d["IAE_rel"]) for d in D if d["IAE_rel"]]
ok("8a. 1 - menor IAE/mínimo dos ensaios", 1 - min(rel), 0)
r = solve_ivp(lambda t, z: [*f.derivadas(z[0], z[1], z[1], 1.0)[:2], 900 + K0 - z[1]], (0, 5000),
              [f.equilibrio(500 + K0)[0], 500 + K0, 0], events=(ev := type("E", (), {"terminal": True, "__call__": lambda s, t, z: z[1] - 900 - K0})()),
              rtol=1e-10, atol=1e-8)
ok("8b. IAE mínimo 500->900 x solve_ivp", abs(iae_minimo(f, 500, 900) / r.y[2, -1] - 1), 2e-3, "relativo")

# 9. Tabela do CSV refeita: índices do degrau 500->900 do PID por tabela.
c = controladores(g)["PID por tabela"]
T = refazer(c, 500, 900, 3000)
e = np.abs(900 - T)
d = next(d for d in D if d["de"] == "500" and d["para"] == "900" and d["controlador"] == "PID por tabela")
ok("9. IAE do CSV x refeito", abs(e.sum() / float(d["IAE"]) - 1), 2e-3, "relativo")

# 10. Código C do Arduino x Python (precisão simples x dupla).
cc = shutil.which("gcc") or shutil.which("cc")
if cc:
    fonte = ('#include <stdio.h>\n#define PROGMEM\n#define pgm_read_byte(p) (*(p))\n#include "leis.h"\n'
             'int main(void){Escalonador E[4]={g_fixo,g_tabela,g_fuzzy,g_fuzzy_T};float e,de,y;'
             'while(scanf("%f %f %f",&e,&de,&y)==3){for(int k=0;k<4;k++){Ganhos g=E[k](e,de,y);'
             'printf("%.8g %.8g %.8g ",g.Kp,g.Ki,g.Kd);}printf("\\n");}return 0;}')
    rng = np.random.default_rng(0)
    X = np.c_[rng.uniform(-150, 150, 4000), rng.uniform(-1, 1, 4000), rng.uniform(100, 1000, 4000)]
    with tempfile.TemporaryDirectory() as tmp:
        open(f"{tmp}/t.c", "w").write(fonte)
        subprocess.run([cc, "-O2", f"-I{AQUI / 'custo_uno'}", f"{tmp}/t.c", "-o", f"{tmp}/t", "-lm"], check=True)
        out = subprocess.run([f"{tmp}/t"], input="\n".join("%.9g %.9g %.9g" % tuple(l) for l in X),
                             text=True, capture_output=True, check=True).stdout
    C = np.array([l.split() for l in out.splitlines()], float)
    P = np.column_stack([np.broadcast_to(v, 4000) for c in controladores(g).values() for v in c(*X.T)])
    ok("10. ganhos em C x Python", np.max(np.abs(C / P - 1)), 1e-4, "relativo")
else:
    print("--    10. pulada, sem compilador C")

print("\nTudo conferido." if not ruins else f"\n{ruins} verificação(ões) falharam.")
raise SystemExit(ruins)
