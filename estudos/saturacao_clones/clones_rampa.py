"""Clones de um MPC com limite de tensão e de rampa (0,5 V por amostra): python clones_rampa.py motor [redes]

Aqui a lei não é um LQR cortado. Variantes, sempre com os 8 episódios extras:
  trava        integrador que congela quando a tensão bate no limite ou na rampa
  tolerancia   igual, mas congelando já a 0,05 V do limite ou da rampa
  observador   sem integrador, com o torque de carga estimado pela tensão aplicada
  linear       observador, copiado por regressão linear nas amostras fora dos limites
"""
import os; os.environ["OMP_NUM_THREADS"] = "1"
import csv, sys, warnings; warnings.filterwarnings("ignore")
from clones_mpc import *
from mpc_rampa import MPCRampa
DV = .5

def simular_rampa(m, f, N, ref, regra, seq=None, ruido=None, carga=None, w0=None, T=4., log=None):
    A, B, V = m.Ad, m.Bd, m.V; n = int(round(T / TS)); w = np.zeros(N) if w0 is None else w0.copy(); i = np.zeros(N); q = np.zeros(N); up = np.zeros(N)
    r = np.broadcast_to(np.asarray(ref, float), (N,)); Y = np.zeros((n, N)); C = np.zeros((n, N), bool); obs = regra == "observador"; ya = None; tol = TOL if regra == "tolerancia" else 1e-6
    for k in range(n):
        y = w + (ruido[k] if ruido is not None else 0.); tl = 0. if carga is None else carga[k]
        if obs and ya is not None: q = q + LOBS * ((y - A[0, 0] * ya - A[0, 1] * ia - B[0, 0] * up) / B[0, 1] - q)
        e = r - y; ur = f(e, i, q, r, up); teto, piso = np.minimum(V, up + DV), np.maximum(-V, up - DV); u = np.clip(ur, piso, teto)
        if log is not None: log.append((e, i.copy(), q.copy(), r, up.copy(), ur, (ur < teto - 1e-6) & (ur > piso + 1e-6)))
        cong = ((ur >= teto - tol) & (e > 0)) | ((ur <= piso + tol) & (e < 0))
        if seq is not None: cong = seq[k]
        if not obs: q = np.where(cong, q, q + TS * e)
        Y[k], C[k] = w, cong; ya, ia, up = y, i, u
        w, i = A[0, 0] * w + A[0, 1] * i + B[0, 0] * u + B[0, 1] * tl, A[1, 0] * w + A[1, 1] * i + B[1, 0] * u + B[1, 1] * tl
    return Y, C

def coletar_rampa(m, prof, regra, extra=8, seed=0, n_ep=20):
    r = np.random.default_rng(seed); n = 300; p = m.p; tm = .08 * p.K * p.v_max / p.R; M = n_ep + extra; tt = np.arange(n) * TS
    R = np.r_[r.uniform(.25, 1.25, n_ep), r.uniform(1., 1.3, extra)] * m.r0; w0 = np.r_[r.uniform(0, .6, n_ep), np.zeros(extra)] * m.r0
    L = np.where(tt[:, None] >= r.uniform(.5, 3., M), r.uniform(0, tm, M), 0); L[:, n_ep:] = 0; log = []
    simular_rampa(m, prof, M, R, regra, ruido=r.normal(0, .0125 * m.r0, (n, M)), carga=L, w0=w0, T=3., log=log)
    A = np.array(log, float).transpose(2, 0, 1).reshape(-1, 7); return A[:, :5], A[:, 5], np.repeat(np.arange(M), n), A[:, 6] > .5

def rodar(j, regra, n):
    p = MotorParams() if j <= 0 else motor_params(j); mo = MPCRampa(p, DV, rho=10., it=1000); mi = MPC(p, dv=DV, rho=10., it=1000); res = []; L = []
    def pi(e, i, q, r, up): u = mi.u(r - e, i, q, r, up=up); res.append(mi.res); return u
    def po(e, i, q, r, up): u = mo.u(e, i, q, r, up); res.append(mo.res); return u
    obs = regra in ("observador", "linear"); reg = "observador" if obs else regra; m, prof = (mo, po) if obs else (mi, pi)
    X, y, ep, liv = coletar_rampa(m, prof, reg)
    if regra == "linear":
        c = []
        for s in range(n):
            tr = liv & ~np.isin(ep, np.random.default_rng(s).choice(28, 6, replace=False)); c.append(np.linalg.lstsq(np.c_[X, np.ones(len(X))][tr], y[tr], rcond=None)[0])
        c = np.array(c).T; f = lambda e, i, q, r, up: c[0] * e + c[1] * i + c[2] * q + c[3] * r + c[4] * up + c[5]; rm = np.nan
    else:
        z = [treinar_mpc(X, y, ep, s, n=32) for s in range(n)]; rm = np.median([b for _, b in z]); s_ = {k: np.stack([np.asarray(a[k]) for a, _ in z]) for k in z[0][0]}
        def f(e, i, q, r, up): h = np.maximum(0, np.einsum("ni,nih->nh", (np.stack([e, i, q, r, up], 1) - s_["xm"]) / s_["xs"], s_["W1"]) + s_["b1"]); return ((h * s_["W2"]).sum(1) + s_["b2"]) * s_["ys"] + s_["ym"]
    for cen, k in (("nominal", 1.), ("ref_1.1", 1.1), ("ref_1.2", 1.2), ("carga", 1.)):
        ref = m.r0 * k; kw = dict(carga=np.where(np.arange(400) >= 200, .05 * p.K * p.v_max / p.R, 0)) if cen == "carga" else {}
        Y0, C0 = simular_rampa(m, prof, 1, ref, reg, **kw); Y, C = simular_rampa(m, f, n, ref, reg, **kw); d = dist(Y, Y0, ref)
        di = dist(simular_rampa(m, f, n, ref, reg, seq=np.repeat(C0, n, 1), **kw)[0], Y0, ref) if not obs else d * np.nan
        L.append(dict(motor=j, variante=regra, cenario=cen, n=n, saltos=int((d > .1).sum()), dist_mediana=np.median(d), dist_max=d.max(), saltos_seq_professor=int((di > .1).sum()) if not obs else "",
            dist_mediana_seq_professor=np.median(di) if not obs else "", os_prof=sobressinal(Y0, ref)[0], itae_prof=itae(Y0, ref)[0], itae_clone=np.median(itae(Y, ref)), rmse_val=rm, residuo_qp=max(res)))
    return L
if __name__ == "__main__":
    ms = [int(v) for v in sys.argv[1].split(",")]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    L = sum(Parallel(4)(delayed(rodar)(j, v, n) for j in ms for v in ("trava", "tolerancia", "observador", "linear")), [])
    with open("resultados/rampa.csv", "w", newline="") as h: w = csv.DictWriter(h, L[0].keys()); w.writeheader(); w.writerows(L)
