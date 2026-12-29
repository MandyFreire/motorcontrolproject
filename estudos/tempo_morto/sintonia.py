"""Sintonia do PID, do Smith com PI e do Smith com PID, com o MESMO critério e a mesma robustez.

Planta: o forno do estudo anterior linearizado em 550 °C, com tempo morto L.

    minimizar  J = (IAE_ref/IAE_ref0 + IAE_carga/IAE_carga0)/2 + 10*média|du|
    sujeito a  Mst <= 1,6   e   sobressinal na referência <= 5 %

IAE_ref0 e IAE_carga0 são os menores valores que um PID alcança em cada ensaio sozinho, com as
mesmas restrições. O termo |du| é o do estudo do forno: ruído de 0,5 °C no termopar, peso 10.
Uso: python sintonia.py. Gera resultados/ganhos.json em cerca de 1 min com 4 núcleos.
"""
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from scipy.optimize import differential_evolution

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.append(str(AQUI.parent / "forno_nao_linear"))
from forno import K0, Forno  # noqa: E402
from malha import Planta, caracteristica, esforco, grade, margem_atraso, pico, resposta_fft, voltas  # noqa: E402

TF, RUIDO, MST, OS_MAX, W_DU, DEGRAU = 10.0, 0.5, 1.6, 5.0, 10.0, 100.0
ATRASOS = (30, 60, 120, 240, 480, 960)
LEIS = ("PID", "Smith + PI", "Smith + PID")
LIM = [(2e-5, 0.1), (1e-7, 1e-3), (1e-4, 20)]              # Kp, Ki, Kd, busca em escala log


def planta(L, T=550.0):
    m = Forno().modelo_local(T + K0)
    return Planta(m["k"], (m["t1"], m["t2"], m["tm"]), L)


def ganhos(x):
    """ln dos parâmetros -> (Kp, Ki, Kd); com dois parâmetros, Kd = 0."""
    X = np.exp(x)
    return X if len(X) == 3 else np.vstack([X, np.zeros_like(X[:1])])


def medir(p, X, lei):
    """IAE da referência e da carga (por °C de degrau e por unidade de k*carga), sobressinal, |du|."""
    sm = None if lei == "PID" else p
    n = int(10 * p.L + 5000)
    yr = resposta_fft(p, X, TF, n, sm)
    yd = resposta_fft(p, X, TF, n, sm, ref=0.0, carga=1 / p.k)
    return (np.abs(1 - yr).sum(-1), np.abs(yd).sum(-1), np.maximum(0, yr.max(-1) - 1) * 100,
            esforco(p, X, TF, RUIDO, sm))


def otimizar(L, lei, pesos, w_du=W_DU, os_max=OS_MAX, mst=MST, seed=1):
    """pesos = (peso da IAE_ref, peso da IAE_carga)."""
    p = planta(L)
    sm = None if lei == "PID" else p
    w = grade(p, 700)

    def J(x):
        x = np.atleast_2d(x.T).T
        X = ganhos(x)
        M = pico(p, X, TF, sm, w)
        out = np.where(np.isfinite(M), 1e7 + 1e3 * np.minimum(M, 1e3), 1e9)   # fora: puxa para dentro
        b = np.flatnonzero(M <= mst)
        if len(b):                                        # Mst baixo não prova estabilidade: Nyquist prova
            ruim = voltas(caracteristica(p, X[:, b], w, TF, sm), w) != 0
            out[b[ruim]] = 1e8
            b = b[~ruim]
        if len(b):
            r, d, os_, du = medir(p, X[:, b], lei)
            v = pesos[0] * r + pesos[1] * d + w_du * du
            v = np.where(os_ <= os_max, v, 1e6 + os_)
            out[b] = v
        return out
    r = differential_evolution(J, np.log(LIM[:2 if lei == "Smith + PI" else 3]), seed=seed, maxiter=90,
                               popsize=14, tol=1e-7, polish=False, vectorized=True, updating="deferred")
    return ganhos(r.x[:, None])[:, 0], float(r.fun)


def relatorio(L, lei, x, J, pesos):
    p = planta(L)
    sm = None if lei == "PID" else p
    X = np.asarray(x)[:, None]
    r, d, os_, du = (float(v[0]) for v in medir(p, X, lei))
    mais, menos = margem_atraso(p, X, TF, sm)
    return {"L": L, "lei": lei, "Kp": x[0], "Ki": x[1], "Kd": x[2], "J": J, "Mst": float(pico(p, X, TF, sm)[0]),
            "IAE_ref": r, "IAE_carga": d, "sobressinal": os_, "du": du, "margem_mais": mais, "margem_menos": menos,
            "pesos": list(pesos)}


def pesos_de(L, **kw):
    """0,5/IAE0 de cada ensaio, com o melhor PID para aquele ensaio sozinho."""
    return tuple(0.5 / otimizar(L, "PID", q, w_du=0.0, **kw)[1] for q in ((1, 0), (0, 1)))


def tudo(L):
    q = pesos_de(L)
    out = []
    for lei in LEIS:
        x, J = otimizar(L, lei, q)
        d = relatorio(L, lei, list(map(float, x)), J, q)
        d["J_semente_2"] = otimizar(L, lei, q, seed=2)[1]
        out.append(d)
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        g = [d for f in [ex.submit(tudo, L) for L in sorted(ATRASOS, reverse=True)] for d in f.result()]
    g.sort(key=lambda d: (d["L"], LEIS.index(d["lei"])))
    (AQUI / "resultados" / "ganhos.json").write_text(json.dumps(g, indent=1) + "\n")
    for d in g:
        print(f"{d['L']:4d} {d['lei']:12s} J={d['J']:.3f}/{d['J_semente_2']:.3f} Mst={d['Mst']:.3f} ref={d['IAE_ref']:.0f} "
              f"carga={d['IAE_carga']:.0f} OS={d['sobressinal']:.1f} du={d['du']:.4f} margem=+{d['margem_mais']:.2f}/-{d['margem_menos']:.2f} "
              f"K={d['Kp']:.4g},{d['Ki']:.4g},{d['Kd']:.4g}")
