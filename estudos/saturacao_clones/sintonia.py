"""Sintoniza e guarda o PID de cada motor: original e com 0,25 V de folga. python sintonia.py 0 80"""
import os; os.environ["OMP_NUM_THREADS"]="1"
import json, sys
from joblib import Parallel, delayed
from scipy.optimize import differential_evolution
from lote import *
from motorlib.tuning import limites_pid
def motor_params(i):
    r = np.random.default_rng(i)
    return MotorParams() if i == 0 else MotorParams().scaled(J=r.uniform(.5, 2), b=r.uniform(.6, 1.5), R=r.uniform(.6, 1.5), L=r.uniform(.4, 1.6), K=r.uniform(.7, 1.5))
FOLGA = .25
def custo(x, p, folga):
    """custo do motorlib.tuning, mais penalidade para pico acima de v_max - folga. x: (3, S)"""
    x = np.atleast_2d(x.T).T; N = x.shape[1]; ref = ref_padrao(p); K = [x[0], x[1], x[2]]
    f = lambda e, I, d: K[0] * e + K[1] * I - K[2] * d
    def rodar(z):
        Y, C, U = simular(f, N, p, ref, K, ruido=z); return Y, np.clip(U, -p.v_max, p.v_max)
    Y, U = rodar(None); z = np.random.default_rng(0).normal(0, .0125 * ref, 600)[:, None] * np.ones((1, N)); Ur = rodar(z)[1]
    r = itae(Y, ref) / ref + 10 * np.maximum(0, sobressinal(Y, ref) - 5) ** 2 + 1e-3 * np.abs(np.diff(Ur, axis=0)).sum(0) / p.v_max * 12 + 100 * np.maximum(0, np.abs(U).max(0) - (p.v_max - folga)) ** 2
    return r if N > 1 else float(r[0])
def um(i, tipo):
    p = motor_params(i)
    if tipo == "original": g = sintonizar_pid(p); K = [g["Kp"], g["Ki"], g["Kd"]]
    else: K = differential_evolution(custo, limites_pid(p), args=(p, FOLGA + .01), seed=1, maxiter=60, popsize=12, tol=1e-6, polish=True, vectorized=True, updating='deferred').x.tolist()
    return i, tipo, K
if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2])
    arq = pathlib.Path(f'resultados/ganhos_{a}_{b}.json'); d = json.loads(arq.read_text()) if arq.exists() else {}
    d = {i: {'original': v['original']} for i, v in d.items() if 'original' in v}
    for i, t, K in Parallel(4, return_as="generator_unordered")(delayed(um)(i, t) for i in range(a, b) for t in ("original", "folga") if t not in d.get(str(i), {})):
        d.setdefault(str(i), {})[t] = K; json.dump(d, open(arq, "w"))
    print("fim", len(d))
