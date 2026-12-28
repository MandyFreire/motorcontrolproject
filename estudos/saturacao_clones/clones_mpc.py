"""Clones neurais de um MPC com limite de tensão: python clones_mpc.py a b [redes]

O MPC soma o erro num integrador q. A tensão que ele devolve nunca passa do limite, então
quem decide congelar q é o teste u >= limite. Cada variante muda professor E rede:
  atual       congela q quando u >= limite e o erro ainda empurra para o limite
  cobertura   atual + 8 episódios do repouso com referência de 1,0 a 1,3
  tolerancia  cobertura, congelando já a 0,05 V do limite
  folga_so    tolerancia sem os episódios extras
  back_saida  a solução do PID ao pé da letra: back-calculation pelo excesso da própria saída
  back_livre  back-calculation pelo excesso da lei sem restrição (LQR), calculada à parte
  observador  sem integrador: estima o torque de carga com a tensão aplicada
  sem_teto    back-calculation pela própria saída, com a rede treinada só fora do limite
  linear      atual, com regressão linear ajustada só fora do limite e cortada em 12 V
"""
import os; os.environ["OMP_NUM_THREADS"] = "1"
import csv, sys, warnings; warnings.filterwarnings("ignore")
from joblib import Parallel, delayed
from lote import *
from mpc import MPC
from sintonia import motor_params

VAR = {  # nome: (regra do integrador, episódios extras, o que se treina)
    "atual": ("trava", 0, "rede"), "cobertura": ("trava", 8, "rede"), "tolerancia": ("folga", 8, "rede"),
    "folga_so": ("folga", 0, "rede"), "back_saida": ("back_saida", 8, "rede"), "back_livre": ("back_livre", 8, "rede"),
    "observador": ("observador", 8, "rede"), "sem_teto": ("back_livre", 8, "rede_livre"), "linear": ("trava", 0, "linear")}
TT, TOL, LOBS = .5, .05, .2

class Lei:
    """Lei do MPC só com limite de tensão. Neste motor ela é igual ao LQR cortado no limite
    (conferido contra o QP em conferir()), o que dispensa resolver o QP a cada amostra."""
    def __init__(s, p):
        s.m = MPC(p); s.p, s.V, s.r0 = p, p.v_max, s.m.r0; s.kq = -s.V * s.m.K[2]
        A, B = s.m.Ad, s.m.Bd[:, :1] * s.V; from scipy.linalg import solve_discrete_are as dare
        Q = np.diag([1 / s.r0**2, 0]); P = dare(A, B, Q, np.array([[.02]])); s.K2 = np.linalg.solve(.02 + B.T @ P @ B, B.T @ P @ A)[0]
    def livre(s, e, i, q, ref, obs=False):
        if obs: is_, us = s.m.alvo(ref, q); return us - s.V * (s.K2[0] * -e + s.K2[1] * (i - is_))
        is_, us = s.m.alvo(ref); return s.m.livre(np.stack([-e, i - is_, q]), us)
    def u(s, e, i, q, ref, obs=False): return np.clip(s.livre(e, i, q, ref, obs), -s.V, s.V)

def simular_mpc(lei, f, N, ref, regra="trava", seq=None, ruido=None, carga=None, w0=None, T=6., log=None, saida_livre=False):
    """f(e, i, q, ref) -> tensão. No observador, q é o torque de carga estimado."""
    A, B, V = lei.m.Ad, lei.m.Bd, lei.V; n = int(round(T / TS)); w = np.zeros(N) if w0 is None else w0.copy(); i = np.zeros(N); q = np.zeros(N)
    r = np.broadcast_to(np.asarray(ref, float), (N,)); Y = np.zeros((n, N)); C = np.zeros((n, N), bool); U = np.zeros((n, N)); obs = regra == "observador"; ya = None
    for k in range(n):
        y = w + (ruido[k] if ruido is not None else 0.); tl = 0. if carga is None else carga[k]
        if obs and ya is not None: q = q + LOBS * ((y - A[0, 0] * ya - A[0, 1] * ia - B[0, 0] * u) / B[0, 1] - q)
        e = r - y; ur = f(e, i, q, r); u = np.clip(ur, -V, V); lim = V - (TOL if regra == "folga" else 0)
        if log is not None: log.append((e, i.copy(), q.copy(), r, ur))
        cong = ((ur >= lim) & (e > 0)) | ((ur <= -lim) & (e < 0))
        if seq is not None: cong = seq[k]
        if regra in ("trava", "folga"): q = np.where(cong, q, q + TS * e)
        elif regra == "back_saida": q = q + TS * e + (u - ur) * TS / (lei.kq * TT)
        elif regra == "back_livre": q = q + TS * e + (u - lei.livre(e, i, q, r)) * TS / (lei.kq * TT)
        Y[k], C[k], U[k] = w, cong, ur; ya, ia = y, i
        w, i = A[0, 0] * w + A[0, 1] * i + B[0, 0] * u + B[0, 1] * tl, A[1, 0] * w + A[1, 1] * i + B[1, 0] * u + B[1, 1] * tl
    return Y, C, U

def coletar_mpc(lei, regra, extra, seed=0, n_ep=20):
    r = np.random.default_rng(seed); n = 300; p = lei.p; tm = .08 * p.K * p.v_max / p.R; M = n_ep + extra; tt = np.arange(n) * TS
    R = np.r_[r.uniform(.25, 1.25, n_ep), r.uniform(1., 1.3, extra)] * lei.r0; w0 = np.r_[r.uniform(0, .6, n_ep), np.zeros(extra)] * lei.r0
    L = np.where(tt[:, None] >= r.uniform(.5, 3., M), r.uniform(0, tm, M), 0); L[:, n_ep:] = 0; Z = r.normal(0, .0125 * lei.r0, (n, M)); log = []
    obs = regra == "observador"; simular_mpc(lei, lambda *a: lei.u(*a, obs), M, R, regra, ruido=Z, carga=L, w0=w0, T=3., log=log)
    A = np.array(log).transpose(2, 0, 1).reshape(-1, 5); return A[:, :4], A[:, 4], np.repeat(np.arange(M), n)

def treinar_mpc(X, y, ep, seed, n=16, livre=None):
    eps = np.unique(ep); val = np.isin(ep, np.random.default_rng(seed).choice(eps, max(1, round(.2 * len(eps))), replace=False)); tr = ~val
    if livre is not None: tr &= livre; val &= livre
    xm, xs, ym, ys = X[tr].mean(0), X[tr].std(0) + 1e-12, y[tr].mean(), y[tr].std()
    m = MLPRegressor(hidden_layer_sizes=(n,), solver="lbfgs", max_iter=2000, max_fun=4000, tol=1e-10, random_state=seed).fit((X[tr] - xm) / xs, (y[tr] - ym) / ys)
    rm = float(np.sqrt(np.mean((m.predict((X[val] - xm) / xs) * ys + ym - y[val]) ** 2)))
    return dict(W1=m.coefs_[0], b1=m.intercepts_[0], W2=m.coefs_[1][:, 0], b2=m.intercepts_[1][0], xm=xm, xs=xs, ym=ym, ys=ys), rm

def mapa(ws):
    s = {k: np.stack([np.asarray(w[k]) for w in ws]) for k in ws[0]}
    def f(e, i, q, r):
        h = np.maximum(0, np.einsum("ni,nih->nh", (np.stack([e, i, q, r], 1) - s["xm"]) / s["xs"], s["W1"]) + s["b1"]); return ((h * s["W2"]).sum(1) + s["b2"]) * s["ys"] + s["ym"]
    return f

def mapa_linear(X, y, ep, n):
    c = []
    for s in range(n):
        tr = ~np.isin(ep, np.random.default_rng(s).choice(np.unique(ep), 4, replace=False)) & (np.abs(y) < np.abs(y).max() - 1e-9); c.append(np.linalg.lstsq(np.c_[X, np.ones(len(X))][tr], y[tr], rcond=None)[0])
    c = np.array(c).T; return lambda e, i, q, r: c[0] * e + c[1] * i + c[2] * q + c[3] * r + c[4]

def conferir(lei):
    """maior diferença entre o QP e o LQR cortado, em malha fechada"""
    d = []; r = np.array([.5, .8, 1., 1.1, 1.2]) * lei.r0
    def f(e, i, q, rf): u = lei.u(e, i, q, rf); d.append(np.abs(lei.m.u(rf - e, i, q, rf) - u).max()); return u
    simular_mpc(lei, f, 5, r, T=2.); return max(d)

def motor(j, n):
    p = MotorParams() if j < 0 else motor_params(j); lei = Lei(p); dq = conferir(lei); L = []
    for nome, (regra, extra, tipo) in VAR.items():
        X, y, ep = coletar_mpc(lei, regra, extra); obs = regra == "observador"; prof = lambda *a, o=obs: lei.u(*a, o); rm = [np.nan]
        if tipo == "linear": f = mapa_linear(X, y, ep, n)
        else:
            z = [treinar_mpc(X, y, ep, s, livre=np.abs(y) < lei.V - 1e-9 if tipo == "rede_livre" else None) for s in range(n)]; f = mapa([a for a, _ in z]); rm = [b for _, b in z]
        for cen, k in (("nominal", 1.), ("ref_1.1", 1.1), ("ref_1.2", 1.2), ("carga", 1.), ("ruido_0.1", 1.)):
            ref = lei.r0 * k; kw = {}
            if cen == "carga": kw["carga"] = np.where(np.arange(600) >= 300, .05 * p.K * p.v_max / p.R, 0)
            if cen == "ruido_0.1": kw["ruido"] = .001 * ref * np.random.default_rng(5000 + j).normal(size=(600, n))
            Y0, C0, U0 = simular_mpc(lei, prof, n, ref, regra, **kw); Y, C, U = simular_mpc(lei, f, n, ref, regra, **kw); d = dist(Y, Y0, ref)
            t = regra in ("trava", "folga"); di = dist(simular_mpc(lei, f, n, ref, regra, seq=C0, **kw)[0], Y0, ref) if t else d * np.nan
            dp = dist(simular_mpc(lei, prof, n, ref, regra, seq=C, **kw)[0], Y0, ref) if t else d * np.nan
            L.append(dict(motor=j, variante=nome, cenario=cen, n=n, saltos=int((d > .1).sum()), dist_mediana=np.median(d), dist_max=d.max(),
                saltos_seq_professor=int((di > .1).sum()) if t else "", dist_mediana_seq_professor=np.median(di) if t else "", saltos_professor_seq_rede=int((dp > .1).sum()) if t else "",
                concordancia=int(((d > .1) == (dp > .1)).sum()) if t else "", os_prof=sobressinal(Y0, ref)[0], itae_prof=itae(Y0, ref)[0], itae_clone=np.median(itae(Y, ref)), rmse_val=np.median(rm),
                erro_final=np.median(np.abs(Y[-50:] - Y0[-50:]).mean(0)) / ref * 100, congela_prof=C0.sum(0).mean(), congela_clone=C.sum(0).mean(), dif_qp=dq))
    return L
if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    L = sum(Parallel(4)(delayed(motor)(j, n) for j in range(a, b)), [])
    with open(f"resultados/mpc_{a}_{b}.csv", "w", newline="") as h: w = csv.DictWriter(h, L[0].keys()); w.writeheader(); w.writerows(L)
