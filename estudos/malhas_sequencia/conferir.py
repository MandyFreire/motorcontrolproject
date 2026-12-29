"""Conferência independente: o ganho por malha do PID calculado pela função de transferência
(T = GC/(1+GC), sem usar o simulador) contra o medido na cadeia."""
import csv, json, pathlib
import numpy as np
from scipy.signal import cont2discrete
AQUI = pathlib.Path(__file__).resolve().parent
g = json.loads((pathlib.Path(__file__).resolve().parents[2] / "results/ctms/ganhos.json").read_text())
m, Ts = g["params"], g["Ts"]
A = np.array([[-m["b"]/m["J"], m["K"]/m["J"]], [-m["K"]/m["L"], -m["R"]/m["L"]]])
Ad, Bd, *_ = cont2discrete((A, np.array([[0], [1/m["L"]]]), np.eye(2), np.zeros((2, 1))), Ts, "zoh")
fator = json.loads((AQUI / "config.json").read_text())["fator_pid_forte"]
def ganho(f, k):
    z = np.exp(2j*np.pi*f*Ts)
    G = np.linalg.solve(z*np.eye(2) - Ad, Bd)[0, 0]
    C = k*(g["pid"]["Kp"] + g["pid"]["Ki"]*Ts*z/(z-1))
    return abs(G*C/(1+G*C))
F = [d for d in csv.DictReader(open(AQUI / "frequencia.csv")) if d["modo"] == "velocidade" and d["malha"] == "2"]
for cn, k in (("pid", 1.0), ("pid_forte", fator)):
    dif = [abs(float(d["ganho"]) - ganho(float(d["f_Hz"]), k)) for d in F if d["controlador"] == cn]
    fs = np.linspace(0.01, 5, 5000)
    gs = [ganho(f, k) for f in fs]
    print(f"{cn}: maior diferença teoria x simulação = {max(dif):.4f}; pico de ganho = {max(gs):.4f} em {fs[int(np.argmax(gs))]:.2f} Hz")
