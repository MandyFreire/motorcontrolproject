"""Malhas em sequência: o distúrbio que entra na malha 1 cresce ou morre até a malha 8?

Motivação: comentário do Rafael Nammur no post (num processo contínuo, cada malha a
jusante pode amplificar o distúrbio). NÃO é controle em cascata (malha interna e externa).

SIMULAÇÃO, modelo didático CTMS, ganhos e pesos de results/ctms sem mudar a sintonia.

    python estudos/malhas_sequencia/malhas.py

Dois jeitos de ligar uma malha na próxima:
  velocidade  cada motor segue a velocidade MEDIDA do anterior (linha em sincronismo)
  torque      o torque extra que o motor k faz para se defender vira carga do motor k+1
O distúrbio externo entra só no motor 1. Todos partem do regime.
"""
import csv
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import brentq

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from motorlib.controllers import PID, MLPController  # noqa: E402
from motorlib.fuzzy import surface_table  # noqa: E402
from motorlib.plant import DCMotor, MotorParams  # noqa: E402
from motorlib.simulate import FRAC_CARGA, FRAC_RUIDO, TS, ref_padrao  # noqa: E402
from motorlib.tuning import make_fuzzy  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
N = 8
T0 = 8.0                       # regime antes disso; malhas ligadas e distúrbio a partir daqui
p = MotorParams()
REF = ref_padrao(p)
T_AMP = FRAC_CARGA * p.K * p.v_max / p.R
I_REG = p.b * REF / p.K        # corrente de regime sem carga
g = json.loads((RAIZ / "results/ctms/ganhos.json").read_text())
PESOS = json.loads((RAIZ / "results/ctms/mlp_pesos.json").read_text())
GRID, TAB = surface_table()


def pid(escala_ki=1.0, escala_kp=1.0):
    x = g["pid"]
    return PID(escala_kp * x["Kp"], escala_ki * x["Ki"], x["Kd"], TS, -p.v_max, p.v_max)


def fuzzy(escala_ke=1.0):
    x = g["fuzzy"]
    return make_fuzzy([escala_ke * x["Ke"], x["Kde"], x["Ku"]], GRID, TAB, p)


def mlp():
    return MLPController(PESOS, TS, -p.v_max, p.v_max)


def cadeia(fab, modo, dist, dur, ruido=0.0, seed=0, n_malhas=N):
    """Devolve desvios (w - REF) [amostra, malha] e tensões, a partir de T0."""
    n0, n = int(round(T0 / TS)), int(round((T0 + dur) / TS))
    ms = [DCMotor(p, TS) for _ in range(n_malhas)]
    cs = [fab() for _ in range(n_malhas)]
    rng = np.random.default_rng(seed)
    W, U = np.zeros((n, n_malhas)), np.zeros((n, n_malhas))
    for k in range(n):
        med = [m.w + (rng.normal(0, ruido) if ruido else 0.0) for m in ms]
        i_ant = [m.i for m in ms]
        for j in range(n_malhas):
            r, carga = REF, 0.0
            if k >= n0:
                if j == 0:
                    carga = dist[k - n0]
                elif modo == "velocidade":
                    r = med[j - 1]
                else:
                    carga = p.K * (i_ant[j - 1] - I_REG)
            W[k, j] = ms[j].w - REF
            U[k, j] = cs[j].update(r, med[j])
            ms[j].step(U[k, j], carga)
    return W[n0:], U[n0:]


def prbs(n, rng_seed, passo=5):
    rng = np.random.default_rng(rng_seed)
    x, out, k = 1.0, np.zeros(n), 0
    while k < n:
        d = passo * rng.integers(1, 8)
        out[k:k + d] = x
        x, k = -x, k + d
    return out


def senoides(n):
    t = np.arange(n) * TS
    s = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate([0.2, 0.7, 1.6, 3.1, 5.0]))
    return s / np.abs(s).max()


def pid_queda_do_fuzzy():
    """PID com Kp e Ki multiplicados pelo mesmo fator até a queda no degrau de carga igualar a do Fuzzy, uma malha só.
    Separa o efeito do TIPO de controlador do efeito de sintonizar para defender carga."""
    d = np.full(400, T_AMP)
    alvo = cadeia(fuzzy, "velocidade", d, 4.0, n_malhas=1)[0].min()
    f = lambda s: cadeia(lambda: pid(s, s), "velocidade", d, 4.0, n_malhas=1)[0].min() - alvo
    return brentq(f, 1.0, 6.0, xtol=1e-4)


def fabrica(nome, fator=None):
    return {"pid": pid, "mlp": mlp, "fuzzy": fuzzy,
            "pid_forte": lambda: pid(fator, fator),
            "fuzzy_ajustado": lambda: fuzzy(escala_ke_ajustada())}[nome]


def escala_ke_ajustada():
    """Perto do zero o Fuzzy PI é um PI com Ti = Kde * Ts / Ke. O Fuzzy do post tem Ti menor
    que o do PID. Aqui só o Ke muda, até o Ti ficar igual ao do PID (Kp / Ki)."""
    x, q = g["fuzzy"], g["pid"]
    return (x["Kde"] * TS / x["Ke"]) / (q["Kp"] / q["Ki"])


CTRL = ["pid", "mlp", "pid_forte", "fuzzy", "fuzzy_ajustado"]
DUR = 2000


def disturbio(nome, n=DUR):
    if nome == "nenhum":
        return np.zeros(n)
    if nome == "degrau":
        return np.full(n, T_AMP)
    if nome == "senoides":
        return T_AMP * senoides(n)
    return T_AMP * prbs(n, int(nome[4:]))


def caso(a):
    modo, dn, cn, ruido, seed, fator = a
    W, U = cadeia(fabrica(cn, fator), modo, disturbio(dn), DUR * TS,
                  FRAC_RUIDO * REF if ruido else 0.0, seed)
    linhas = []
    for j in range(N):
        e = W[:, j] / REF * 100
        fora = np.nonzero(np.abs(e) > 2)[0]
        linhas.append(dict(
            ruido=ruido, semente=seed, modo=modo, disturbio=dn, controlador=cn, malha=j + 1,
            pico_pct=np.abs(e).max(), queda_pct=-e.min(), acima_pct=max(0.0, e.max()),
            rms_pct=np.sqrt(np.mean(e ** 2)),
            recuperacao_s=(fora[-1] + 1) * TS if len(fora) else 0.0,
            var_u_V_s=np.abs(np.diff(U[:, j])).sum() / (DUR * TS),
            saturado_pct=np.mean(np.abs(U[:, j]) >= p.v_max * (1 - 1e-6)) * 100))
    return linhas, (f"{cn}|{modo}", W) if dn == "degrau" and not ruido else None


def caso_freq(a):
    """Ganho por malha: senoide de torque no motor 1, amplitude da fundamental em cada malha."""
    modo, f, cn, fator = a
    meio = int(round(max(4, int(np.ceil(8 * f))) / f / TS))
    t = np.arange(2 * meio) * TS
    W, _ = cadeia(fabrica(cn, fator), modo, T_AMP * np.sin(2 * np.pi * f * t), 2 * meio * TS)
    ex = np.exp(-2j * np.pi * f * t[meio:])
    A = 2 * np.abs((W[meio:] * ex[:, None]).mean(0)) / REF * 100
    return [dict(modo=modo, f_Hz=f, controlador=cn, malha=j + 1, amp_pct=A[j],
                 ganho=A[j] / A[j - 1] if j else np.nan) for j in range(N)]


def main():
    fator = pid_queda_do_fuzzy()
    print(f"PID forte: Kp e Ki x {fator:.4f}; Fuzzy ajustado: Ke x {escala_ke_ajustada():.4f}")
    modos = ("velocidade", "torque")
    limpos = ["degrau", "senoides"] + [f"prbs{s}" for s in range(10)]
    casos = [(m, d, c, 0, 0, fator) for m in modos for d in limpos for c in CTRL]
    casos += [(m, d, c, 1, 100 + s, fator) for m in modos for d in ("nenhum", "degrau")
              for c in CTRL for s in range(10)]
    fs = [float(x) for x in np.round(np.geomspace(0.05, 3.0, 25), 3)]
    with ProcessPoolExecutor() as ex:
        r = list(ex.map(caso, casos, chunksize=4))
        q = list(ex.map(caso_freq, [(m, f, c, fator) for m in modos for f in fs for c in CTRL],
                        chunksize=4))
    grava("cadeia.csv", [x for a, _ in r for x in a])
    grava("frequencia.csv", [x for a in q for x in a])
    np.savez_compressed(AQUI / "series.npz", **{b[0]: b[1].astype("f4") for _, b in r if b})
    (AQUI / "config.json").write_text(json.dumps(
        {"fator_pid_forte": fator, "escala_ke_ajustada": escala_ke_ajustada(), "N": N, "REF": REF}))


def grava(nome, linhas):
    with open(AQUI / nome, "w", newline="") as f:
        w = csv.DictWriter(f, linhas[0])
        w.writeheader()
        w.writerows({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in l.items()} for l in linhas)


if __name__ == "__main__":
    main()
