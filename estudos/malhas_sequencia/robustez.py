"""Pico de ganho por malha do PID quando o motor real difere do modelo da sintonia (teoria linear).
Uso: robustez.py"""
import json, pathlib
import numpy as np
from scipy.signal import cont2discrete
g = json.loads((pathlib.Path(__file__).resolve().parents[2] / "results/ctms/ganhos.json").read_text())
Ts, fs = g["Ts"], np.geomspace(0.02, 8, 1500)
z = np.exp(2j*np.pi*fs*Ts)
def pico(**k):
    m = dict(g["params"])
    for n, v in k.items(): m[n] *= v
    A = np.array([[-m["b"]/m["J"], m["K"]/m["J"]], [-m["K"]/m["L"], -m["R"]/m["L"]]])
    Ad, Bd, *_ = cont2discrete((A, np.array([[0], [1/m["L"]]]), np.eye(2), np.zeros((2, 1))), Ts, "zoh")
    G = np.array([np.linalg.solve(x*np.eye(2) - Ad, Bd)[0, 0] for x in z])
    L = G*(g["pid"]["Kp"] + g["pid"]["Ki"]*Ts*z/(z-1))
    T = abs(L/(1+L)); return T.max(), fs[T.argmax()]
for k in ({}, {"J":2,"b":1.2}, {"J":2}, {"J":.5}, {"b":.7}, {"b":1.3}, {"R":.8}, {"R":1.2}, {"L":.7}, {"L":1.3}, {"K":1.3}):
    a, f = pico(**k); print(k or "nominal", f"pico {a:.3f} em {f:.2f} Hz -> em 7 passagens x{a**7:.2f}")
