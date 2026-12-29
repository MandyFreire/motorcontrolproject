"""O fuzzy no erro oscila em regime? Mede os últimos 1000 s de um degrau sem ruído e o esforço em
patamar com ruído de 0,5 °C. Grava resultados/regime.csv. Uso: python estabilidade.py"""
import numpy as np

from comparar import arred, grava, todos
from forno import Forno
from simular import simular

if __name__ == "__main__":
    f, L = Forno(), []
    for nome, c in todos().items():
        for r in (300, 600, 900):
            s = simular(f, c, np.full(4000, float(r)), r - 100, 4000)
            q = simular(f, c, np.full(3000, float(r)), r, 3000, ruido=0.5)
            L.append({"controlador": nome, "T": r,
                      "pico_a_pico_T_C": arred(np.ptp(s["T"][-1000:])),
                      "pico_a_pico_u_pct": arred(100 * np.ptp(s["u"][-1000:])),
                      "ruido_dp_T_C": arred(q["T"][500:].std()),
                      "ruido_du_medio_pct": arred(100 * np.abs(np.diff(q["u"][500:, 0])).mean())})
            print(L[-1])
    grava("regime.csv", L)
