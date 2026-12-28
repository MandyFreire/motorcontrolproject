"""Testes sugeridos nos comentários do post (dez/2026). Tudo em SIMULAÇÃO, modelo CTMS.

1. Derivativa sob ruído (sugestão: com ruído de medição a parcela D pode ser inviável,
   restando o PI). Compara o PID sintonizado com o mesmo controlador sem D (Kd = 0).
2. Distúrbio com espectro rico (sugestão: avaliar além do degrau de carga). Torque de
   carga em PRBS e em soma de senoides, mesma amplitude do degrau usado no post.
3. Bancada mais realista (sugestão: ruído, amostragem, discretização). Medição quantizada
   em 2 % da referência, 1 amostra de atraso de cálculo e ruído 4x maior que o do post.

Usa os ganhos e pesos já gerados por run_all.py (results/ctms). Não muda a sintonia.
"""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from _caminho import RAIZ  # noqa: F401  (ajusta sys.path)
from motorlib.controllers import PID, MLPController
from motorlib.fuzzy import surface_table
from motorlib.plant import DCMotor, MotorParams
from motorlib.simulate import FRAC_CARGA, FRAC_RUIDO, TS, ref_padrao
from motorlib.tuning import make_fuzzy

RES = RAIZ / "results" / "ctms"
SAIDA = RAIZ / "results" / "comentarios"
SAIDA.mkdir(parents=True, exist_ok=True)
NOMES = {"pid": "PID", "pi": "PI (Kd = 0)", "fuzzy": "Fuzzy PI", "mlp": "MLP (clone do PID)"}
CORES = {"pid": "#1f77b4", "pi": "#7f7f7f", "fuzzy": "#d62728", "mlp": "#2ca02c"}

p = MotorParams()
REF = ref_padrao(p)
T_AMP = FRAC_CARGA * p.K * p.v_max / p.R       # mesma amplitude do degrau de carga do post
T0, TF = 1.5, 12.0                              # carga entra depois da partida


def controladores():
    g = json.loads((RES / "ganhos.json").read_text())
    w = json.loads((RES / "mlp_pesos.json").read_text())
    grid, tab = surface_table()
    gp, gf = g["pid"], g["fuzzy"]
    return {
        "pid": PID(gp["Kp"], gp["Ki"], gp["Kd"], TS, -p.v_max, p.v_max),
        "pi": PID(gp["Kp"], gp["Ki"], 0.0, TS, -p.v_max, p.v_max),
        "fuzzy": make_fuzzy([gf["Ke"], gf["Kde"], gf["Ku"]], grid, tab, p),
        "mlp": MLPController(w, TS, -p.v_max, p.v_max),
    }, g


def prbs(n, passo_min, seed=3):
    rng = np.random.default_rng(seed)
    x, out, k = 1.0, np.zeros(n), 0
    while k < n:
        dur = passo_min * rng.integers(1, 8)
        out[k:k + dur] = x
        x = -x
        k += dur
    return out


def senoides(t):
    # 0,2 a 5 Hz, fases fixas; normalizada para pico 1
    f = [0.2, 0.7, 1.6, 3.1, 5.0]
    s = sum(np.sin(2 * np.pi * fi * t + i) for i, fi in enumerate(f))
    return s / np.max(np.abs(s))


def simular(ctrl, torque, ruido=0.0, quant=0.0, atraso=0, seed=0, t_final=TF):
    motor = DCMotor(p, TS)
    ctrl.reset()
    rng = np.random.default_rng(seed)
    n = int(round(t_final / TS))
    t = np.arange(n) * TS
    w, u = np.zeros(n), np.zeros(n)
    fila = [0.0] * (atraso + 1)
    y = 0.0
    for k in range(n):
        y_med = y + (rng.normal(0.0, ruido) if ruido else 0.0)
        if quant:
            y_med = np.round(y_med / quant) * quant
        fila.append(ctrl.update(REF, y_med))
        u[k] = fila.pop(0)
        w[k] = y
        y = motor.step(u[k], torque[k])
    return t, w, u


def metricas(t, w, u):
    m = t >= T0
    e = REF - w[m]
    return {
        "IAE": float(np.sum(np.abs(e)) * TS),
        "desvio_max_pct": float(np.max(np.abs(e)) / REF * 100),
        "desvio_rms_pct": float(np.sqrt(np.mean(e ** 2)) / REF * 100),
        "variacao_u_V_por_s": float(np.sum(np.abs(np.diff(u[m]))) / (t[-1] - T0)),
    }


def tabela(titulo, res):
    nomes = list(res)
    mets = list(res[nomes[0]])
    L = [f"### {titulo}", "", "| Métrica | " + " | ".join(NOMES[k] for k in nomes) + " |",
         "|" + "---|" * (len(nomes) + 1)]
    for m in mets:
        L.append(f"| {m} | " + " | ".join(f"{res[k][m]:.3f}" for k in nomes) + " |")
    return "\n".join(L) + "\n"


def main():
    ctrls, g = controladores()
    n = int(round(TF / TS))
    t = np.arange(n) * TS
    on = (t >= T0).astype(float)
    disturbios = {
        "degrau": T_AMP * on,
        "prbs": T_AMP * prbs(n, passo_min=5) * on,          # trocas a cada 50 a 350 ms
        "senoides": T_AMP * senoides(t) * on,
    }
    md = ["# Testes sugeridos nos comentários (simulação, modelo didático CTMS)", "",
          f"Referência {REF:.4g} rad/s, Ts {TS * 1000:.0f} ms, ±{p.v_max:.0f} V, "
          f"amplitude do torque {T_AMP:.4g} N.m (a mesma do degrau do post).",
          f"Ganhos do PID usados no post: Kp {g['pid']['Kp']:.4g}, Ki {g['pid']['Ki']:.4g}, "
          f"Kd {g['pid']['Kd']:.2e}.", ""]
    series = {}
    for nome, tq in disturbios.items():
        res = {}
        for k, c in ctrls.items():
            tt, w, u = simular(c, tq, ruido=FRAC_RUIDO * REF)
            res[k] = metricas(tt, w, u)
            series[(nome, k)] = (tt, w)
        md.append(tabela(f"Distúrbio {nome} com o ruído do post ({FRAC_RUIDO * 100:.2f} % da ref.)", res))

    # bancada mais dura: medição quantizada em 2 % da referência (o modelo CTMS gira a
    # ~0,8 rad/s, então um encoder real precisaria de alta resolução ou janela maior),
    # 1 amostra de atraso de cálculo e ruído 4x o do post
    quant = 0.02 * REF
    res = {}
    for k, c in ctrls.items():
        tt, w, u = simular(c, disturbios["prbs"], ruido=4 * FRAC_RUIDO * REF, quant=quant, atraso=1)
        res[k] = metricas(tt, w, u)
        series[("bancada", k)] = (tt, w)
    md.append(tabela(f"Bancada mais dura: PRBS, ruído 4x, medição quantizada em 2 % da ref., "
                     "1 amostra de atraso", res))
    (SAIDA / "resultados.md").write_text("\n".join(md))

    fig, axs = plt.subplots(2, 2, figsize=(11, 7), dpi=130, sharex=True)
    for ax, cen in zip(axs.flat, ["degrau", "prbs", "senoides", "bancada"]):
        for k in ctrls:
            tt, w = series[(cen, k)]
            ax.plot(tt, w, color=CORES[k], lw=1.1, ls="--" if k in ("mlp", "pi") else "-",
                    label=NOMES[k])
        ax.axhline(REF, color="k", lw=0.6, ls=":")
        ax.set_title(cen)
        ax.grid(alpha=0.3)
    axs[0, 0].legend(fontsize=8)
    axs[1, 0].set_xlabel("tempo (s)")
    axs[1, 1].set_xlabel("tempo (s)")
    fig.suptitle("Distúrbios sugeridos nos comentários – simulação")
    fig.tight_layout()
    fig.savefig(SAIDA / "disturbios.png")
    print("\n".join(md))


if __name__ == "__main__":
    main()
