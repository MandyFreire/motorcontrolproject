"""Conferências do estudo, cerca de 20 s: python conferir.py"""
import os; os.environ["OMP_NUM_THREADS"] = "1"
import warnings; warnings.filterwarnings("ignore")
from scipy.optimize import LinearConstraint, minimize
from clones_mpc import *
from mpc_rampa import MPCRampa
from motorlib.controllers import MLPController
from motorlib.simulate import cenarios, simular as simular_repo

def lote_igual_ao_repositorio():
    p, K = MotorParams(), ganhos_ctms(); w, _ = treinar(*coletar(make_pid(K, p), params=p), 4)
    q = dict(W1=w["W1"], b1=w["b1"], W2=w["W2"], b2=w["b2"], x_mean=w["xm"], x_std=w["xs"], y_mean=w["ym"], y_std=w["ys"])
    return np.abs(simular_repo(MLPController(q, TS, -12, 12), cenarios(p)["nominal"])[1] - simular(mapa_redes([w]), 1, p, ref_padrao(p), K)[0][:, 0]).max()

def rampa_igual_a_outro_solver(n=6):
    """QP com rampa: ADMM contra o trust-constr do scipy, em estados sorteados"""
    m = MPCRampa(MotorParams(), .5, rho=10., it=1500); g = np.random.default_rng(0); pior = 0; o = np.ones(m.N)
    for _ in range(n):
        r, up = g.uniform(.5, 1.2) * m.r0, g.uniform(-6, 12); w = g.uniform(0, 1.2) * r; i_, us = m.base.alvo(r, 0.); i = g.uniform(0, 1.2) * i_
        u = m.u(np.array([r - w]), np.array([i]), 0., np.array([r]), np.array([up]))[0]; c = m.F @ np.array([w - r, i - i_]); d = np.zeros(m.N); d[0] = (up - us) / m.V; D = m.dv / m.V
        x = minimize(lambda x: .5 * x @ m.H @ x + c @ x, np.zeros(m.N), jac=lambda x: m.H @ x + c, hess=lambda x: m.H, method="trust-constr",
                     constraints=LinearConstraint(m.C, np.r_[o * (-1 - us / m.V), d - D], np.r_[o * (1 - us / m.V), d + D]), options=dict(gtol=1e-9, xtol=1e-11, maxiter=800)).x
        pior = max(pior, abs(x[0] * m.V + us - u))
    return pior

if __name__ == "__main__":
    for nome, valor, limite in (("simulador em lote x repositório (rad/s)", lote_igual_ao_repositorio(), 1e-12),
                                ("MPC só com limite de tensão x LQR cortado (V)", conferir(Lei(MotorParams())), 1e-4),
                                ("MPC com rampa, ADMM x trust-constr (V)", rampa_igual_a_outro_solver(), 1e-3)):
        print(f"{nome}: {valor:.1e}"); assert valor < limite, nome
