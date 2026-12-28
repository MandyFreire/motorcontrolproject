"""Segundo professor: MPC com limite de tensão E de rampa |u_k - u_(k-1)| <= dv, sem integrador.

Com a rampa, a lei deixa de ser um LQR cortado, e a cópia linear deixa de ser exata. A rejeição
de carga vem do mesmo observador de clones_mpc.py. O QP condensado é resolvido por ADMM.
"""
import numpy as np
from scipy.linalg import solve_discrete_are
from mpc import MPC

class MPCRampa:
    def __init__(s, p, dv, N=20, ru=.02, rho=1., it=600):
        s.base = m = MPC(p); s.p, s.N, s.dv, s.it, s.rho, s.V, s.r0 = p, N, dv, it, rho, p.v_max, m.r0; s.Ad, s.Bd = m.Ad, m.Bd
        A, B = m.Ad, m.Bd[:, :1] * s.V; Q = np.diag([1 / s.r0**2, 0]); P = solve_discrete_are(A, B, Q, [[ru]]); s.K = np.linalg.solve(ru + B.T @ P @ B, B.T @ P @ A)[0]
        pot = [np.linalg.matrix_power(A, k) for k in range(N + 1)]; Phi = np.vstack(pot[1:]); G = np.zeros((2 * N, N))
        for j in range(N):
            for k in range(j, N): G[2 * k:2 * k + 2, j] = (pot[k - j] @ B)[:, 0]
        Qb = np.kron(np.eye(N), Q); Qb[-2:, -2:] = P; H = G.T @ Qb @ G + ru * np.eye(N); esc = np.trace(H) / N
        s.H, s.F = H / esc, G.T @ Qb @ Phi / esc; s.C = np.vstack([np.eye(N), np.eye(N) - np.eye(N, k=-1)]); s.M = np.linalg.inv(s.H + rho * s.C.T @ s.C)
    def linear(s, e, i, d, ref, up):
        """LQR cortado na tensão e na rampa, para comparação"""
        is_, us = s.base.alvo(ref, d); u = us - s.V * (-s.K[0] * e + s.K[1] * (i - is_)); return np.clip(np.clip(u, up - s.dv, up + s.dv), -s.V, s.V)
    def u(s, e, i, d, ref, up):
        is_, us = s.base.alvo(ref, d); th = np.stack([-e, i - is_]); g = s.F @ th; D = s.dv / s.V; o = np.ones((s.N, 1)); r = np.zeros((s.N, len(e))); r[0] = (up - us) / s.V
        lo, hi = np.vstack([o * (-1 - us / s.V), r - D]), np.vstack([o * (1 - us / s.V), r + D]); z = np.clip(0 * hi, lo, hi); y = 0 * z
        for _ in range(s.it):
            x = s.M @ (s.C.T @ (s.rho * z - y) - g); Cx = 1.6 * (s.C @ x) - .6 * z; zn = np.clip(Cx + y / s.rho, lo, hi); y += s.rho * (Cx - zn); dz = np.abs(zn - z).max(); z = zn
        s.res = max(np.abs(s.C @ x - z).max(), dz); return np.clip(np.clip(z[0] * s.V + us, up - s.dv, up + s.dv), -s.V, s.V)
