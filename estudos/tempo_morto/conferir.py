"""Auditoria: refaz cada conta importante por um caminho que não usa o código que a gerou.

Uso: python conferir.py. Termina com erro se alguma verificação falhar. Menos de 1 min.
"""
import csv
import json
import math

from sintonia import AQUI, MST, RUIDO, TF, medir, planta  # primeiro: ajusta o caminho

import numpy as np
from scipy.integrate import solve_ivp

from comparar import ANTIGO, pid_simc
from forno import K0, Forno
from forno_atraso import simular
from malha import Planta, esforco, margem_atraso, pico, responder, resposta_fft

G = json.loads((AQUI / "resultados" / "ganhos.json").read_text())
ruins = 0


def ok(nome, valor, limite, unidade=""):
    global ruins
    passou = valor <= limite
    ruins += not passou
    print(f"{'ok   ' if passou else 'FALHA'} {nome}: {valor:.3g} {unidade} (limite {limite:g})")


col = lambda *x: np.array(x, float)[:, None]
modelo = lambda d, p: None if d["lei"] == "PID" else p

# 1. Planta discreta: resposta ao degrau contra a fórmula contínua do degrau de três polos reais.
p = planta(240)
k, t = p.k, np.arange(0, 6000)
x, y = np.zeros(3), []
for i in t:
    y.append(x.sum())
    x = p.a * x + (1 - p.a) * p.r * (i >= p.d)
f3 = sum(k * ti ** 2 / np.prod([ti - tj for tj in p.ts if tj != ti]) * (1 - np.exp(-np.maximum(0, t - 240) / ti)) for ti in p.ts)
ok("1. planta discreta x fórmula contínua", np.max(np.abs(np.array(y) - f3)) / k, 1e-9, "relativo")

# 2. Resposta por FFT (usada na sintonia) x recursão no tempo, nos 18 ajustes.
pior = 0
for d in G:
    p, X = planta(d["L"]), col(d["Kp"], d["Ki"], d["Kd"])
    a = resposta_fft(p, X, TF, 4000, modelo(d, p), 1.0, 1 / p.k)[0]
    pior = max(pior, np.max(np.abs(a - responder(p, X, TF, 4000, modelo(d, p), 1.0, 1 / p.k)[0][:, 0])))
ok("2. resposta por FFT x recursão no tempo", pior, 1e-5, "°C por °C")

# 3. Fórmula do erro integrado com carga (nota, seção 4.3): 1/Ki no PID e k*L + 1/Ki no Smith.
pior = 0
for d in G:
    p = planta(d["L"])
    y = responder(p, col(d["Kp"], d["Ki"], d["Kd"]), TF, 40000, modelo(d, p), 0.0, 1 / p.k)[0]
    teoria = 1 / (p.k * d["Ki"]) + (0 if d["lei"] == "PID" else d["L"])
    pior = max(pior, abs(y.sum() / teoria - 1))
ok("3. erro integrado com carga x fórmula", pior, 1e-3, "relativo")


# 4. Estabilidade: maior raiz do polinômio característico, um passo antes e um depois da margem.
def maior_raiz(p, X, sm):
    pol = np.polynomial.polynomial
    a = TF / (TF + p.h)
    Kp, Ki, Kd = X
    # tudo em potências de z^-1
    nC = pol.polyadd(pol.polyadd(Kp * pol.polymul([1, -1], [1, -a]), Ki * p.h * np.array([1, -a])),
                     Kd * (1 - a) / p.h * pol.polymul([1, -1], [1, -1]))
    dC = pol.polymul([1, -1], [1, -a])

    def rapida(q):
        n, den = np.zeros(1), np.ones(1)
        for r, ai in zip(q.r, q.a):
            n, den = pol.polyadd(pol.polymul(n, [1, -ai]), pol.polymul(den, [0, r * (1 - ai)])), pol.polymul(den, [1, -ai])
        return n, den
    nP, dP = rapida(p)
    num = pol.polymul(nP, np.r_[np.zeros(p.d), 1])
    if sm is not None:                                  # mesmo denominador: o modelo tem os mesmos polos
        num = pol.polyadd(num, pol.polymul(rapida(sm)[0], np.r_[1, np.zeros(sm.d - 1), -1]))
    c = pol.polyadd(pol.polymul(dC, dP), pol.polymul(nC, num))
    return np.max(np.abs(np.roots(np.trim_zeros(c, "b"))))


erros = casos = 0
for L, X, smith in ((30, ANTIGO, False), (240, ANTIGO, True), (480, ANTIGO, True), (120, [next(d for d in G if d["L"] == 120 and d["lei"] == "Smith + PID")[c] for c in ("Kp", "Ki", "Kd")], True)):
    p = planta(L)
    sm = p if smith else None
    mais, menos = margem_atraso(p, np.array(X)[:, None], TF, sm)
    for fr, estavel in ((1 + mais - 0.02, True), (1 + mais + 0.03, False), (1 - menos + 0.02, True), (1 - menos - 0.03, False)):
        if fr <= 0:
            continue
        r = maior_raiz(planta(fr * L), X, sm)
        casos += 1
        erros += (r < 1) != estavel
ok(f"4. margem de tempo morto x raízes do polinômio, erros em {casos} casos", erros, 0)

# 5. Esforço por ruído: fórmula em frequência x sorteio de 200.000 amostras.
d = next(d for d in G if d["L"] == 60 and d["lei"] == "Smith + PID")
p, X = planta(60), col(d["Kp"], d["Ki"], d["Kd"])
u = responder(p, X, TF, 200000, p, 0.0, ruido=np.random.default_rng(3).normal(0, RUIDO, 200000))[1][5000:, 0]
ok("5. |du| médio x sorteio", abs(np.abs(np.diff(u)).mean() / esforco(p, X, TF, RUIDO, p)[0] - 1), 1e-2, "relativo")

# 6. Contra números publicados: Grimholt e Skogestad (2018), tabela 1, com k = 1 e tempo morto 1.
#    Cada linha: tau, PI (kc, ti, IAE saída, IAE carga) e Smith com PI (idem). Mst publicado: 1,59.
TAB = ((1, (0.54, 1.10, 2.08, 2.04), (1.37, 0.93, 1.69, 1.68)),
       (8, (3.47, 4.04, 3.10, 1.16), (9.94, 3.35, 2.04, 1.38)),
       (20, (8.42, 5.16, 3.67, 0.61), (22.7, 3.31, 2.34, 1.12)))
perto = longe = pm = formula = 0
for tau, *leis in TAB:
    p = Planta(1.0, (tau,), 1.0, 0.01)
    for (kc, ti, iy, iu), sm in zip(leis, (None, p)):
        X = col(kc, kc / ti, 0)
        yy = resposta_fft(p, X, 1.0, 30000, sm, 0.0, 0.0, 1.0)[0]
        yu = resposta_fft(p, X, 1.0, 30000, sm, 0.0, 1.0)[0]
        a, b = (np.abs(v).sum() * p.h for v in (yy, yu))
        M = pico(p, X, 1.0, sm)[0]
        print(f"      tau = {tau:2d} {'Smith' if sm else 'PI   '} IAE saída {a:.3f} ({iy})  IAE carga {b:.3f} ({iu})  Mst {M:.3f} (1.59)")
        dif = max(abs(a / iy - 1), abs(b / iu - 1))
        if sm and tau > 1:
            longe = max(longe, dif)
        else:
            perto = max(perto, dif)
        if sm:
            formula = max(formula, abs(b / (1 + ti / kc) - 1))
        pm = max(pm, abs(M - 1.59))
ok("6a. Mst x tabela publicada, 6 linhas", pm, 0.01)
ok("6b. IAE x tabela publicada, PI e Smith com tau = 1", perto, 0.02, "relativo")
ok("6c. IAE do Smith com carga x fórmula k*L + ti/kc", formula, 0.005, "relativo")
print(f"aviso 6d. IAE x tabela publicada, Smith com tau = 8 e 20: diferença de até {longe:.1%}, sem causa identificada (nota, seção 9)")

# 7. SIMC à mão em L = 240 s (nota, seção 5).
th = 240 + 5 + 0.5
Kc, tI, tD = 730.1 / (1199 * 2 * th), min(730.1, 8 * th), 69.5 + 5
ok("7. SIMC refeito", max(abs(a / b - 1) for a, b in zip(pid_simc(240), (Kc * (1 + tD / tI), Kc / tI, Kc * tD))), 2e-3, "relativo")


# 8. Simulação do forno não linear refeita em escalares, com outro integrador e os números da
#    nota do forno. O tempo morto é uma fila, e o Smith usa a equação contínua do modelo interno.
def forno_a_mao(z, u):
    troca = 5.670374e-8 * 0.035 * (z[0] ** 4 - z[1] ** 4)
    perda = 0.6 * (z[1] - 298.15) + 5.670374e-8 * 0.048 * (z[1] ** 4 - 298.15 ** 4)
    return [(8000 * u - troca) / 700, (troca - perda) / 4500, (z[1] - z[2]) / 10]


def refazer(X, L, T0, r, n, smith):
    Kp, Ki, Kd = X
    T = T0 + K0
    Te, u0 = Forno().equilibrio(T)
    m = planta(L)
    casc = lambda q, z, u: [(m.k * u - z[0]) / m.ts[0], (z[0] - z[1]) / m.ts[1], (z[1] - z[2]) / m.ts[2]]
    x, q0, qd, I, D, ant = np.array([Te, T, T]), np.zeros(3), np.zeros(3), u0, 0.0, None
    fila, saida = [u0] * L, []
    op = {"method": "DOP853", "rtol": 1e-9, "atol": 1e-8}
    for _ in range(n):
        saida.append(x[1] - K0)
        v = x[2] - K0 + (q0[2] - qd[2] if smith else 0)
        ant = v if ant is None else ant
        D = (TF * D + (v - ant)) / (TF + 1)
        ant, e = v, r - v
        b = Kp * e + I + Ki * e - Kd * D
        if not ((b > 1 and e > 0) or (b < 0 and e < 0)):
            I += Ki * e
        u = min(1.0, max(0.0, Kp * e + I - Kd * D))
        fila.append(u)
        ua = fila.pop(0)
        x = solve_ivp(lambda t, z: forno_a_mao(z, ua), (0, 1), x, **op).y[:, -1]
        if smith:
            q0 = solve_ivp(lambda t, z: casc(m, z, u - u0), (0, 1), q0, **op).y[:, -1]
            qd = solve_ivp(lambda t, z: casc(m, z, ua - u0), (0, 1), qd, **op).y[:, -1]
    return np.array(saida)


ref, pior = {}, 0
for lei in ("PID", "Smith + PID"):
    d = next(d for d in G if d["L"] == 60 and d["lei"] == lei)
    X = [d["Kp"], d["Ki"], d["Kd"]]
    ref[lei] = refazer(X, 60, 500.0, 600.0, 1500, lei != "PID")
    s = simular(Forno(), X, 60, 600.0, 500.0, 1500, None if lei == "PID" else planta(60))[0][:, 0]
    pior = max(pior, np.max(np.abs(s - ref[lei])))
ok("8. forno não linear x outro integrador", pior, 1e-2, "°C")

# 9. Número do CSV refeito a partir da trajetória do item 8 (cauda pelo código principal).
D = list(csv.DictReader(open(AQUI / "resultados" / "degraus.csv", encoding="utf-8")))
d = next(d for d in D if d["L"] == "60" and d["controlador"] == "Smith + PID")
e = np.abs(600 - ref["Smith + PID"])
fora = np.flatnonzero(e > 2)[-1] + 1
ok("9. acomodação do CSV x refeita", abs(fora - float(d["acomodacao"])), 1, "s")

# 10. Nenhum ajuste passa dos limites declarados.
ok("10. maior Mst dos 18 ajustes", max(d["Mst"] for d in G), MST + 0.002)
ok("10. maior sobressinal na referência", max(d["sobressinal"] for d in G), 5.001, "%")

print("\nTudo conferido." if not ruins else f"\n{ruins} verificação(ões) falharam.")
raise SystemExit(ruins)
