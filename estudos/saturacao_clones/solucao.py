"""Compara soluções em vários motores: python solucao.py a b"""
import os; os.environ["OMP_NUM_THREADS"] = "1"
import csv, json, sys, warnings; warnings.filterwarnings("ignore")
from joblib import Parallel, delayed
from lote import *
from sintonia import motor_params
G = json.loads(pathlib.Path("resultados/ganhos_0_80.json").read_text())
def borda(X, y, ep, vmax, vezes=10):
    """repete as amostras de treino a menos de 0,5 V do limite"""
    m = np.abs(np.abs(y) - vmax) < .5; q = np.r_[np.arange(len(y)), np.repeat(np.nonzero(m)[0], vezes - 1)]
    return X[q], y[q], ep[q]
def linear(X, y, ep, s):
    v = np.isin(ep, np.random.default_rng(s).choice(np.unique(ep), 4, replace=False)); c = np.linalg.lstsq(np.c_[X, np.ones(len(X))][~v], y[~v], rcond=None)[0]
    return c
def motor(i, n=40):
    p = motor_params(i); r0 = ref_padrao(p); Ko, Kf = G[str(i)]["original"], G[str(i)]["folga"]; L = []
    it_ref = {k: itae(simular(mapa_pid(Ko), 1, p, r0 * k, Ko)[0], r0 * k)[0] for k in (1., 1.1, 1.2)}
    Do = coletar_modo(p, Ko, "propria"); W = [treinar(*Do, s)[0] for s in range(n)]
    casos = {"atual": (Ko, "propria", W), "borda": (Ko, "propria", None), "back": (Ko, "back", None), "parcial": (Ko, "parcial", None), "atual_cob": (Ko, "propria", None), "back_cob": (Ko, "back", None), "parcial_cob": (Ko, "parcial", None), "parcial_so_rede": (Ko, "parcial", W), "folga": (Kf, "propria", None), "linear": (Ko, "propria", "lin")}
    for nome, (K, modo, ws) in casos.items():
        if ws == "lin":
            c = np.stack([linear(*Do, s) for s in range(n)], 1); f = lambda e, I, d, c=c: c[0] * e + c[1] * I + c[2] * d + c[3]
        else:
            if ws is None:
                D = coletar_modo(p, K, modo, extra=8 if nome.endswith('cob') else 0); D = borda(*D, p.v_max) if nome == "borda" else D; ws = [treinar(*D, s)[0] for s in range(n)]
            f = mapa_redes(ws)
        mp = "propria" if nome == "parcial_so_rede" else modo
        for cen in ("nominal", "ref_1.1", "ref_1.2", "carga", "ruido_0.1"):
            k = float(cen[4:]) if cen.startswith("ref") else 1.; ref = r0 * k; kw = {}
            if cen == "carga": kw["carga"] = np.where(np.arange(600) >= 300, .05 * p.K * p.v_max / p.R, 0)
            if cen == "ruido_0.1": kw["ruido"] = .001 * ref * np.random.default_rng(5000 + i).normal(size=(600, n))
            Y = simular(f, n, p, ref, K, modo=modo, **kw)[0]; Y0, _, U0 = simular(mapa_pid(K), n, p, ref, K, modo=mp, **kw); d = dist(Y, Y0, ref)
            L.append(dict(motor=i, metodo=nome, cenario=cen, saltos=int((d > .1).sum()), n=n, dist_mediana=np.median(d), dist_max=d.max(), pico_V=U0.max(), itae_pid_rel=itae(Y0, ref)[0] / it_ref[k] if cen in ("nominal", "ref_1.1", "ref_1.2") else "", os_pid=sobressinal(Y0, ref)[0]))
    return L
if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2]); L = sum(Parallel(4)(delayed(motor)(i) for i in range(a, b)), [])
    with open(f"resultados/solucao_{a}_{b}.csv", "w", newline="") as h: w = csv.DictWriter(h, L[0].keys()); w.writeheader(); w.writerows(L)
