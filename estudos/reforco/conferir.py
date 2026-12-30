"""Refaz as contas por outro caminho. Termina em "Tudo conferido." ou para com erro.

O segundo caminho não usa rede.simular: a rede é calculada neurônio por neurônio, amostra por
amostra, com o motor do motorlib.
"""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from criterio import BASE_G, BASE_S, GRANDE, SEQ, X_PID, PASSA, custo, custo2, custo3, passagem, sorteio
from motorlib.controllers import PID, MLPController
from leis import P0
from motorlib.plant import DCMotor
from rede import ALFA_D, AQUI, RES, TM, TS, VMAX, WMAX, Linear, Rede, pico_sensibilidade, rede_publicada, simular
from testar import carregar_tudo
from treino import montar

n = 0


def ok(nome, dif, lim):
    global n
    n += 1
    print(f"{n:2d}. {nome}: diferença {dif:.2g} (limite {lim:g})")
    if not dif <= lim:
        sys.exit("FALHOU")


class Escalar:
    """Uma política gravada, neurônio por neurônio."""

    def __init__(self, r):
        self.r, self.x = r, r["x"]
        self.ni = len(r["norma"]["mx"]) if "norma" in r else (4 if len(self.x) == 4 else 3)
        self.integ, self.df, self.yf = 0.0, 0.0, None

    def lei(self, ent):
        x = self.x
        if "norma" not in self.r:
            if self.ni == 3:
                e, i, d = ent
                return x[0] * e + x[1] * i - x[2] * d
            ref, y, i, d = ent
            return x[0] * (x[3] * ref - y) + x[1] * i - x[2] * d
        m, q = self.r["norma"], self.ni
        z = [(a - b) / c for a, b, c in zip(ent, m["mx"], m["sx"])]
        s = x[-1]
        for h in range(8):
            soma = x[q * 8 + h] + sum(z[j] * x[j * 8 + h] for j in range(q))
            s += max(0.0, soma) * x[(q + 1) * 8 + h]
        return s * m["sy"] + m["my"]

    def update(self, r, y):
        am = TM / (TM + TS) if self.ni == 4 else 0.0
        ant = y if self.yf is None else self.yf
        self.yf = am * ant + (1 - am) * y
        self.df = ALFA_D * self.df + (1 - ALFA_D) * (self.yf - ant) / TS
        e = r - self.yf
        ent = lambda i: (e, i, self.df) if self.ni == 3 else (r, self.yf, i, self.df)
        novo = self.integ + e * TS
        v = self.lei(ent(novo))
        if (v > VMAX and e > 0) or (v < -VMAX and e < 0):
            v = self.lei(ent(self.integ))
        else:
            self.integ = novo
        return min(max(v, -VMAX), VMAX)


def rodar(ctrl, p, R, T, ruido):
    m, w, W, U = DCMotor(p, TS), 0.0, [], []
    for r, q, v in zip(R, T, ruido):
        u = ctrl.update(r, w + v)
        W.append(w)
        U.append(u)
        w = m.step(u, q)
    return np.array(W), np.array(U)


def main():
    pol = json.loads((RES / "politicas.json").read_text())
    melhor = {k: min(v.values(), key=lambda q: q["J"]) for k, v in pol.items()}
    E = GRANDE
    # 1 e 2. rede e PID publicados contra o motorlib
    pub = json.loads((AQUI.parents[1] / "results/ctms/mlp_pesos.json").read_text())
    for nome, lei, faz in (("rede publicada, lote contra motorlib (V)", Rede(*rede_publicada()), lambda: MLPController(pub, TS, -VMAX, VMAX)),
                           ("PID publicado, lote contra motorlib (V)", Linear(X_PID), lambda: PID(*X_PID, TS, -VMAX, VMAX))):
        U, dif = simular(lei, E)[1][0], 0
        for s in range(0, E.S, 8):
            c = faz()
            c.reset()
            dif = max(dif, np.abs(rodar(c, E.motores[s], E.R[s], E.T[s], E.ruido[s])[1] - U[s]).max())
        ok(nome, dif, 1e-9)
    # 3. todas as políticas, neurônio por neurônio
    dif = 0
    for r in melhor.values():
        U = simular(montar(r), E)[1][0]
        for s in (0, 17, 40):
            dif = max(dif, np.abs(rodar(Escalar(r), E.motores[s], E.R[s], E.T[s], E.ruido[s])[1] - U[s]).max())
    ok("políticas treinadas, neurônio por neurônio (V)", dif, 1e-8)
    # 4. J gravado, com a conta escrita por extenso
    dif = 0
    for k, r in melhor.items():
        W, U = (a[0] for a in simular(montar(r), E))
        er = np.abs(E.R - W)
        j = 0.5 * (np.mean(er[:, :300].sum(1) * TS / BASE_G["iae_ref"][0]) + np.mean(er[:, 300:].sum(1) * TS / BASE_G["iae_carga"][0]))
        if k[-1] in "23":
            W = simular(montar(r), SEQ)[0][0]
            j = 0.5 * j + 0.5 * np.mean(np.abs(SEQ.R - W).sum(1) * TS / BASE_S[0][0])
        dif = max(dif, abs(j - r["J"]))
        full = float(({"2": custo2, "3": custo3}.get(k[-1], custo))(montar(r))[0])
        assert abs(full - r["J"]) < 1e-9, k
    print(f"    maior parcela de penalidade no custo gravado: {dif:.2g}")
    ok("custo gravado contra o recalculado sem penalidade", dif, 0.02)
    # 5. ganhos locais por diferença numérica
    dif = 0
    for k, r in melhor.items():
        lei, ni = montar(r), 4 if "4" in k else 3
        x = np.array([[[0.5, 0.48, 0.3, 0.01] if ni == 4 else [0.02, 0.3, 0.01]]])
        g = lei.gradiente(x)[0, 0]
        for j in range(ni):
            h = np.zeros(ni)
            h[j] = 1e-6
            dif = max(dif, abs(((lei.saida(x + h) - lei.saida(x - h)) / 2e-6)[0, 0] - g[j]))
    ok("ganhos locais da rede contra diferença finita", dif, 1e-5)
    # 6. o estimador de gradiente num problema com resposta conhecida: -(a1*x1² + a2*x2² + a3*x3²)
    g, th, a, m = np.random.default_rng(0), np.array([1.0, -2.0, 0.5]), np.array([1.0, 3.0, 0.2]), 200000
    eps = g.standard_normal((m, 3))
    f = lambda q: -(a * q**2).sum(1)
    est, exato = ((f(th + 0.05 * eps) - f(th - 0.05 * eps))[:, None] * eps).mean(0) / (2 * 0.05), -2 * a * th
    erro_padrao = np.sqrt(((exato**2).sum() + exato**2) / m)          # variância de (g·eps)*eps_i
    ok("gradiente por direções sorteadas contra o exato (erros padrão)", np.abs((est - exato) / erro_padrao).max(), 4)
    # 7. razão de IAE em 1.000 motores contra o CSV, nos 12 primeiros por fora
    S = sorteio(1000, 8484)
    L = carregar_tudo()[0]
    dif = 0
    for k in ("rede3_clone2", "rede4_clone3", "pid4_cma2"):
        W = simular(L[k], S)[0][0]
        for s in range(12):
            w = rodar(Escalar(melhor[k]), S.motores[s], S.R[s], S.T[s], S.ruido[s])[0]
            dif = max(dif, np.abs(w - W[s]).max())
        q = np.abs(S.R - W).sum(1)
        p = np.abs(S.R - simular(Linear(X_PID), S)[0][0]).sum(1)
        linha = next(l for l in csv.DictReader(open(RES / "motores.csv")) if l["politica"] == k)
        dif = max(dif, abs(np.prod((q / p) ** (1 / 1000)) - float(linha["razao_iae"])))
    ok("teste em motores novos, por fora e contra o CSV", dif, 1e-5)
    # 8. limites
    fora = max(max(pico_sensibilidade(montar(r))[0] - 1.6 for r in melhor.values()), 0)
    ok("Ms acima de 1,6", fora, 1e-3)
    p = [float(passagem(simular(montar(melhor[k]), SEQ)[0], SEQ)[0]) for k in ("pid4_cma2", "rede4_clone3", "rede4_zero3")]
    ok("passagem do alvo acima do limite da 3ª rodada (%)", max(max(p) - PASSA, 0), 1e-2)
    # 9. código C
    if shutil.which("gcc"):
        fonte = '#include <stdio.h>\n#include "lei.h"\nint main(void){Estado s={0};float r,y;while(scanf("%f %f",&r,&y)==2)printf("%.9g\\n",passo(&s,r,y));return 0;}'
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "m.c").write_text(fonte)
            subprocess.run(["gcc", "-O2", "-I", str(AQUI / "custo_uno"), "-o", f"{t}/m", f"{t}/m.c", "-lm"], check=True)
            W, U = simular(L["rede4_clone3"], E)
            sai = subprocess.run([f"{t}/m"], input="\n".join(f"{r:.9g} {y:.9g}" for r, y in zip(E.R[30], W[0, 30] + E.ruido[30])),
                                 capture_output=True, text=True, check=True).stdout
        ok("rede em C, float, contra Python (V)", np.abs(np.array(sai.split(), float) - U[0, 30]).max(), 5e-3)
    # 11. a rede publicada girando ao contrário, com o código do motorlib
    fim = {}
    for nome, c in (("rede", MLPController(pub, TS, -VMAX, VMAX)), ("pid", PID(*X_PID, TS, -VMAX, VMAX))):
        c.reset()
        fim[nome] = rodar(c, P0, np.full(400, -0.6 * WMAX), np.zeros(400), np.zeros(400))[0][-1] / WMAX
    ok("giro ao contrário, rede publicada para em −23 % e o PID em −60 %", max(abs(fim["rede"] + 0.233), abs(fim["pid"] + 0.6)), 2e-3)
    print("Tudo conferido.")


if __name__ == "__main__":
    main()
