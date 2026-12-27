"""MPC linear do motor com limite de tensão e, opcionalmente, de corrente ou de rampa, resolvido em lote.

min  soma_k [ (e_k/r0)^2 + qi (q_k/r0)^2 + ru ((u_k - u_s)/v_max)^2 ] + custo terminal
s.a. |u_k| <= v_max,  i_k <= i_max (opcional),  |u_k - u_(k-1)| <= dv (opcional)

e = ref - w, q = integral de e, u_s = tensão de regime do modelo. O QP condensado é
resolvido por ADMM (forma do OSQP) com matriz fatorada uma vez por motor.
"""
import numpy as np
from scipy.linalg import solve_discrete_are
from motorlib.plant import DCMotor
from motorlib.simulate import TS, ref_padrao

class MPC:
    def __init__(s, p, N=20, qi=4.0, ru=.02, i_max=None, rho=.3, it=400, dv=None):
        m = DCMotor(p, TS); s.p, s.N, s.it, s.i_max = p, N, it, i_max; s.r0 = ref_padrao(p); V = p.v_max; s.V = V
        A = np.zeros((3, 3)); A[:2, :2] = m._a; A[2] = [-TS, 0, 1]          # estado [dw, di, q], q+ = q - Ts dw
        B = np.array([m._b[0][0], m._b[1][0], 0.0])[:, None] * V             # entrada normalizada du/V
        s.Ad, s.Bd = np.array(m._a), np.array(m._b)
        Q = np.diag([1 / s.r0**2, 0, qi / s.r0**2]); R = np.array([[ru]])
        P = solve_discrete_are(A, B, Q, R); s.K = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A)[0]
        Phi = np.vstack([np.linalg.matrix_power(A, k + 1) for k in range(N)])
        G = np.zeros((3 * N, N))
        for j in range(N):
            for k in range(j, N): G[3 * k:3 * k + 3, j] = (np.linalg.matrix_power(A, k - j) @ B)[:, 0]
        Qb = np.kron(np.eye(N), Q); Qb[-3:, -3:] = P
        H = G.T @ Qb @ G + ru * np.eye(N); s.F = G.T @ Qb @ Phi; esc = np.trace(H) / N; H /= esc; s.F = s.F / esc
        C = np.eye(N)
        if i_max: s.Ci = G[1::3] / i_max; s.Pi = Phi[1::3] / i_max; C = np.vstack([C, s.Ci])
        s.dv = dv
        if dv: C = np.vstack([C, np.eye(N) - np.eye(N, k=-1)])
        s.H, s.C, s.rho = H, C, rho; s.M = np.linalg.inv(H + 1e-6 * np.eye(N) + rho * C.T @ C)
        s.xs = np.linalg.solve(np.eye(2) - s.Ad, s.Bd[:, 0]); s.gi, s.gu = s.xs[1] / s.xs[0], 1 / s.xs[0]
        s.gd = np.linalg.solve(np.eye(2) - s.Ad, s.Bd[:, 1])                # efeito do torque de carga no regime
    def alvo(s, ref, tl=0.0):
        """corrente e tensão de regime para a referência, com torque de carga estimado"""
        us = (ref - s.gd[0] * tl) * s.gu; return s.xs[1] * us + s.gd[1] * tl, us
    def livre(s, th, us): return us - s.V * (s.K @ th)
    def resolver(s, th, us, up=None):
        """th: (3, B) = [w-ref, i-i_s, q]; devolve u (B,), exatamente dentro do limite"""
        g = s.F @ th; lo = np.tile(-1 - us / s.V, (s.N, 1)); hi = np.tile(1 - us / s.V, (s.N, 1))
        if s.i_max:
            liv = s.Pi @ th + s._is / s.i_max; hi = np.vstack([hi, 1 - liv]); lo = np.vstack([lo, np.full_like(liv, -1e9)])
        if s.dv:
            r = np.zeros((s.N, len(us))); r[0] = (up - us) / s.V; D = s.dv / s.V; lo = np.vstack([lo, r - D]); hi = np.vstack([hi, r + D])
        z = np.clip(np.zeros_like(hi), lo, hi); y = np.zeros_like(z)
        for _ in range(s.it):
            x = s.M @ (s.C.T @ (s.rho * z - y) - g); Cx = 1.6 * (s.C @ x) - .6 * z
            zn = np.clip(Cx + y / s.rho, lo, hi); y += s.rho * (Cx - zn); z = zn
        s.res = np.abs(s.C @ x - z).max()
        u = z[0] * s.V + us
        if s.dv: u = np.clip(u, up - s.dv, up + s.dv)
        return np.clip(u, -s.V, s.V)
    def u(s, w, i, q, ref, tl=0.0, up=None):
        s._is, us = s.alvo(ref, tl); return s.resolver(np.stack([w - ref, i - s._is, q]), us, up)
