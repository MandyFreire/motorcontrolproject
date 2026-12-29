"""Custo por cálculo contra IAE, ITAE e ISE dos três controladores do projeto.

Usa os ganhos e pesos publicados em results/ctms, sem sintonizar nada de novo.
    python estudos/custo_x_erro/custo_x_erro.py        # grava tabela.csv
"""
import csv
import json
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ))
from motorlib.controllers import MLPController            # noqa: E402
from motorlib.fuzzy import surface_table                  # noqa: E402
from motorlib.plant import MotorParams                    # noqa: E402
from motorlib.simulate import T_CARGA, TS, cenarios, simular  # noqa: E402
from motorlib.tuning import make_fuzzy, make_pid          # noqa: E402

# Ciclos médios por cálculo medidos com arduino/benchmark/benchmark_ciclos.c no simavr
# (ATmega328P a 16 MHz). Passo a passo no README desta pasta.
CICLOS = {"PID": 3882, "Fuzzy PI": 5984, "Rede neural": 17607}

p = MotorParams()
g = json.loads((RAIZ / "results/ctms/ganhos.json").read_text())
w = json.loads((RAIZ / "results/ctms/mlp_pesos.json").read_text())
ctrl = {"PID": make_pid([g["pid"][k] for k in ("Kp", "Ki", "Kd")], p),
        "Fuzzy PI": make_fuzzy([g["fuzzy"][k] for k in ("Ke", "Kde", "Ku")], *surface_table(), p),
        "Rede neural": MLPController(w, TS, -p.v_max, p.v_max)}


def indices(t, e):
    """Soma retangular com passo TS, a mesma regra do motorlib. t começa em 0."""
    return {"IAE": np.sum(np.abs(e)) * TS, "ITAE": np.sum(t * np.abs(e)) * TS, "ISE": np.sum(e ** 2) * TS}


linhas = []
for ensaio, cen in (("referencia", "nominal"), ("carga", "carga")):
    c = cenarios(p)[cen]
    for nome, k in ctrl.items():
        t, y, _ = simular(k, c)
        m = t >= (T_CARGA if ensaio == "carga" else 0)     # na carga, o relógio zera na entrada dela
        linhas.append({"ensaio": ensaio, "controlador": nome, "ciclos": CICLOS[nome],
                       "ms_por_calculo": round(CICLOS[nome] / 16000, 3),
                       **{i: f"{v:.6g}" for i, v in indices(t[m] - t[m][0], c.ref - y[m]).items()}})
with open(AQUI / "tabela.csv", "w", newline="", encoding="utf-8") as h:
    esc = csv.DictWriter(h, linhas[0].keys(), lineterminator="\n")
    esc.writeheader()
    esc.writerows(linhas)
for d in linhas:
    print(d)

# Conferência: IAE e ITAE da referência e IAE da carga têm de bater com results/ctms/metricas.json.
R = json.loads((RAIZ / "results/ctms/metricas.json").read_text())["controladores"]
for (ens, nome), chave in {("referencia", "PID"): "pid", ("referencia", "Fuzzy PI"): "fuzzy",
                           ("referencia", "Rede neural"): "mlp", ("carga", "PID"): "pid",
                           ("carga", "Fuzzy PI"): "fuzzy", ("carga", "Rede neural"): "mlp"}.items():
    d = next(x for x in linhas if (x["ensaio"], x["controlador"]) == (ens, nome))
    pares = ([("IAE", R[chave]["nominal"]["IAE"]), ("ITAE", R[chave]["nominal"]["ITAE"])]
             if ens == "referencia" else [("IAE", R[chave]["carga"]["IAE_carga"])])
    for i, v in pares:
        assert abs(float(d[i]) / v - 1) < 1e-4, (ens, nome, i, d[i], v)
print("Confere com results/ctms/metricas.json.")
