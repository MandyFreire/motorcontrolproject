"""CMA-ES (Hansen, "The CMA Evolution Strategy: A Tutorial"), em lote, só com numpy.

Entrou porque a evolução diferencial sozinha parava em mínimos diferentes conforme a semente no
fuzzy de 16 parâmetros (J de 0,785 em duas sementes e 0,768 em outra). Usada em todos.
"""
import numpy as np


def cma(f, lim, x0=None, sigma=0.2, semente=1, geracoes=400, pop=48, tol=1e-6):
    """Minimiza f(X), X com uma linha por candidato, dentro da caixa lim. Devolve x, f, avaliações."""
    lo, hi = np.array(lim, float).T
    n, g = len(lo), np.random.default_rng(semente)
    m = g.uniform(0.1, 0.9, n) if x0 is None else (np.clip(x0, lo, hi) - lo) / (hi - lo)
    mu = pop // 2
    w = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
    w /= w.sum()
    me = 1 / (w**2).sum()
    cs, cc = (me + 2) / (n + me + 5), (4 + me / n) / (n + 4 + 2 * me / n)
    ds = 1 + 2 * max(0, np.sqrt((me - 1) / (n + 1)) - 1) + cs
    c1 = 2 / ((n + 1.3)**2 + me)
    cm = min(1 - c1, 2 * (me - 2 + 1 / me) / ((n + 2)**2 + me))
    chi = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
    C, ps, pc = np.eye(n), np.zeros(n), np.zeros(n)
    fb = f((lo + m * (hi - lo))[None])[0]
    xb, hist, av = m.copy(), [], 1
    for k in range(geracoes):
        d, B = np.linalg.eigh(C)
        d = np.sqrt(np.maximum(d, 1e-20))
        Y = (g.standard_normal((pop, n)) * d) @ B.T
        X = m + sigma * Y
        Xc = np.clip(X, 0, 1)
        v = f(lo + Xc * (hi - lo))
        av += pop
        o = np.argsort(v + 1.0 * ((X - Xc)**2).sum(1))     # a penalidade só ordena quem saiu da caixa
        if v.min() < fb:
            fb, xb = v.min(), Xc[v.argmin()].copy()
        y = w @ Y[o[:mu]]
        m = m + sigma * y
        ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * me) * (B @ ((B.T @ y) / d))
        hs = np.linalg.norm(ps) / np.sqrt(1 - (1 - cs)**(2 * k + 2)) < (1.4 + 2 / (n + 1)) * chi
        pc = (1 - cc) * pc + hs * np.sqrt(cc * (2 - cc) * me) * y
        C = ((1 - c1 - cm) * C + c1 * (np.outer(pc, pc) + (1 - hs) * cc * (2 - cc) * C)
             + cm * (Y[o[:mu]].T * w) @ Y[o[:mu]])
        C = (C + C.T) / 2
        sigma *= np.exp((cs / ds) * (np.linalg.norm(ps) / chi - 1))
        hist.append(v.min())
        if k > 60 and max(hist[-40:]) - min(hist[-40:]) < tol:
            break
    return lo + xb * (hi - lo), float(fb), av
