"""Simulador em lote: N controladores ao mesmo tempo, mesmas equações do motorlib.

Cada controlador é um mapa estático f(e, integral, derivada) -> tensão. A decisão de
congelar o integrador fica separada de f, para poder trocá-la sem mexer na rede:
  propria   a tensão do próprio controlador decide (igual ao repositório)
  pid       a tensão que o PID professor daria no mesmo estado decide
  imposta   segue uma sequência de congelamentos gravada em outra simulação (seq)
  nenhuma   integrador nunca congela
  back      back-calculation com constante Tt
  parcial   integra só a fração do passo que leva a tensão até o limite (contínuo).
            Usa as duas avaliações de f que a integração condicional já faz.
"""
import json, os, sys, pathlib
import numpy as np
REPO = pathlib.Path(os.environ.get("MOTOR_REPO", pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(REPO))
from sklearn.neural_network import MLPRegressor
from motorlib.plant import DCMotor, MotorParams
from motorlib.simulate import TS, ref_padrao
from motorlib.ml import coletar
from motorlib.tuning import make_pid, sintonizar_pid

AL = 2 / 3  # Tf = 2 Ts

def ganhos_ctms():
    g = json.loads((REPO / "results/ctms/ganhos.json").read_text())["pid"]
    return [g["Kp"], g["Ki"], g["Kd"]]

def treinar(X, y, ep, seed, n=8, ativ="relu"):
    """Mesma receita de motorlib.ml.treinar, com largura e ativação livres."""
    eps = np.unique(ep); nv = max(1, int(round(.2 * len(eps))))
    val = np.isin(ep, np.random.default_rng(seed).choice(eps, nv, replace=False))
    xm, xs, ym, ys = X[~val].mean(0), X[~val].std(0), y[~val].mean(), y[~val].std()
    m = MLPRegressor(hidden_layer_sizes=(n,), activation=ativ, solver="lbfgs", max_iter=5000, tol=1e-10,
                     random_state=seed).fit((X[~val] - xm) / xs, (y[~val] - ym) / ys)
    rmse = float(np.sqrt(np.mean((m.predict((X[val] - xm) / xs) * ys + ym - y[val]) ** 2)))
    return dict(W1=m.coefs_[0], b1=m.intercepts_[0], W2=m.coefs_[1][:, 0],
                b2=m.intercepts_[1][0], xm=xm, xs=xs, ym=ym, ys=ys, ativ=ativ), rmse

def mapa_redes(ws):
    s = {k: np.stack([np.asarray(w[k]) for w in ws]) for k in ("W1", "b1", "W2", "b2", "xm", "xs", "ym", "ys")}
    g = (lambda v: np.maximum(0, v)) if ws[0]["ativ"] == "relu" else np.tanh
    def f(e, I, d):
        z = (np.stack([e, I, d], 1) - s["xm"]) / s["xs"]
        h = g(np.einsum("ni,nih->nh", z, s["W1"]) + s["b1"])
        return ((h * s["W2"]).sum(1) + s["b2"]) * s["ys"] + s["ym"]
    return f

def mapa_pid(K):
    return lambda e, I, d: K[0] * e + K[1] * I - K[2] * d

def simular(f, N, p, ref, K, modo="propria", vmax=None, ruido=None, seq=None, Tt=.5, T=6.0, carga=None, w0=None, log=None):
    """ruido: matriz (passos, N) já em unidades de velocidade. Devolve y, congelou, folga."""
    vmax = p.v_max if vmax is None else vmax
    m = DCMotor(p, TS); a, b = m._a, m._b; fp = mapa_pid(K)
    w = np.zeros(N) if w0 is None else w0.copy(); i = np.zeros(N); I = np.zeros(N); d = np.zeros(N); yp = None
    n = int(round(T / TS)); rr = np.asarray(ref, float); rr = rr if rr.ndim == 2 else np.broadcast_to(rr, (n,)); tl = np.zeros(n) if carga is None else carga; Y = np.zeros((n, N)); C = np.zeros((n, N), bool); U = np.zeros((n, N))
    for k in range(n):
        y = w + (ruido[k] if ruido is not None else 0.0)
        yp = y if yp is None else yp
        e = rr[k] - y; d = AL * d + (1 - AL) * (y - yp) / TS; yp = y
        I2 = I + e * TS; ur = f(e, I2, d)
        dec = fp(e, I2, d) if modo == "pid" else ur
        cong = ((dec > vmax) & (e > 0)) | ((dec < -vmax) & (e < 0))
        if modo == "imposta": cong = seq[k]
        if modo == "parcial":
            u0 = f(e, I, d); lim = np.sign(e) * vmax; du = ur - u0
            th = np.where(cong, np.clip((lim - u0) / np.where(np.abs(du) < 1e-12, 1e-12, du), 0, 1), 1.0)
            I2 = I + th * (I2 - I); ur = f(e, I2, d); C[k] = cong
            u = np.clip(ur, -vmax, vmax); I = I2; cong = np.zeros(N, bool)
        if modo in ("nenhuma", "back"): cong = np.zeros(N, bool)
        if modo != "parcial":
            u = np.clip(np.where(cong, f(e, I, d), ur), -vmax, vmax)
            I = np.where(cong, I, I2)
        if modo == "back": I = I + (u - ur) * TS / (K[1] * Tt)
        Y[k], C[k], U[k] = w, C[k] | cong, ur
        if log is not None: log.append((e, I.copy(), d.copy(), f(e, I, d)))
        w, i = a[0][0] * w + a[0][1] * i + b[0][0] * u + b[0][1] * tl[k], a[1][0] * w + a[1][1] * i + b[1][0] * u + b[1][1] * tl[k]
    return Y, C, U

def dist(Y, Y0, ref):
    return np.sqrt(((Y - Y0) ** 2).mean(0)) / ref * 100

def sobressinal(Y, ref): return np.maximum(0, Y.max(0) / ref - 1) * 100
def itae(Y, ref): return ((np.arange(len(Y)) * TS)[:, None] * np.abs(ref - Y)).sum(0) * TS

def coletar_modo(p, K, modo, Tt=.5, n_ep=20, seed=0, extra=0):
    """motorlib.ml.coletar em lote, com o anti-windup escolhido. Mesmos sorteios.
    extra: episódios adicionais que partem do repouso, com referência de 1,0 a 1,3."""
    r = np.random.default_rng(seed); ref0 = ref_padrao(p); n = 300; tm = .08 * p.K * p.v_max / p.R
    R = np.zeros((n, n_ep)); Z = np.zeros((n, n_ep)); L = np.zeros((n, n_ep)); w0 = np.zeros(n_ep)
    for j in range(n_ep):
        R[:, j] = r.uniform(.25, 1.25) * ref0; tc = r.uniform(.5, 3.0); tq = r.uniform(0, tm); w0[j] = r.uniform(0, .6) * ref0
        Z[:, j] = r.normal(0, .0125 * ref0, n); L[:, j] = np.where(np.arange(n) * TS >= tc, tq, 0)
    if extra:
        M = extra; Rx = np.ones((n, 1)) * r.uniform(1.0, 1.3, M) * ref0; Zx = r.normal(0, .0125 * ref0, (n, M))
        R, Z, L, w0 = np.c_[R, Rx], np.c_[Z, Zx], np.c_[L, np.zeros((n, M))], np.r_[w0, np.zeros(M)]; n_ep += M
    log = []; simular(mapa_pid(K), n_ep, p, R, K, modo=modo, Tt=Tt, ruido=Z, carga=L, w0=w0, T=3.0, log=log)
    A = np.array(log)                                   # (n, 4, ep)
    A = A.transpose(2, 0, 1).reshape(-1, 4)
    return A[:, :3], A[:, 3], np.repeat(np.arange(n_ep), n)
