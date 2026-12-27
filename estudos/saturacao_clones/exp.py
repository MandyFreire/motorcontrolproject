"""Roda uma parte do experimento: python exp.py causa|largura|motores|ruido|satprof"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
import csv, sys, warnings; warnings.filterwarnings("ignore")
from scipy.stats import spearmanr
from joblib import Parallel, delayed
from lote import *
SAIDA = pathlib.Path(__file__).parent / "resultados"; SAIDA.mkdir(exist_ok=True)
def grava(nome, linhas):
    with open(SAIDA / f"{nome}.csv", "w", newline="") as h:
        w = csv.DictWriter(h, linhas[0].keys()); w.writeheader(); w.writerows(linhas)
def dados(p, K): return coletar(make_pid(K, p), params=p)
def redes(p, K, n, J, larg=8, ativ="relu"):
    D = dados(p, K); r = Parallel(J)(delayed(treinar)(*D, s, larg, ativ) for s in range(n))
    return [a for a, _ in r], np.array([b for _, b in r])
def par(p, K, ref, f, N, seq_pid=False, **kw):
    """clone e PID sob as mesmas condições; mudou = padrão de congelamento diferente"""
    Y0, C0, U0 = simular(mapa_pid(K), N, p, ref, K, **kw)
    if seq_pid: kw = {**kw, "modo": "imposta", "seq": C0}
    Y, C, U = simular(f, N, p, ref, K, **kw)
    return dist(Y, Y0, ref), (C != C0).any(0), sobressinal(Y, ref), itae(Y, ref), Y0, U0

def causa():
    p, K = MotorParams(), ganhos_ctms(); ref = ref_padrao(p); ws, val = redes(p, K, 100, 2); f = mapa_redes(ws)
    # confere o simulador em lote contra o do repositório
    from motorlib.controllers import MLPController; from motorlib.simulate import simular as sr, cenarios
    er = 0
    for j in (0, 4, 28):
        w = ws[j]; q = dict(W1=w["W1"], b1=w["b1"], W2=w["W2"], b2=w["b2"], x_mean=w["xm"], x_std=w["xs"], y_mean=w["ym"], y_std=w["ys"])
        er = max(er, np.abs(sr(MLPController(q, TS, -12, 12), cenarios(p)["nominal"])[1] - simular(f, 100, p, ref, K)[0][:, j]).max())
    print("diferença máxima lote x repositório", er)
    L = []; res = {}
    for nome, kw in {"original": {}, "decisao_do_pid": {"modo": "pid"}, "sem_limite": {"vmax": 1e6}, "sem_antiwindup": {"modo": "nenhuma"}, "back_calculation": {"modo": "back"}}.items():
        dd, mud, os_, it, Y0, U0 = par(p, K, ref, f, 100, **kw); res[nome] = dd
        print(f"{nome:17s} mudou={mud.sum():3d} dist mediana={np.median(dd):.5f} max={dd.max():.5f} acima de 0,1%={(dd > .1).sum()} rho(val,dist)={spearmanr(val, dd)[0]:.2f} sobressinal {os_.min():.3f} a {os_.max():.3f}")
        L += [dict(condicao=nome, semente=s, rmse_val=val[s], mudou=int(mud[s]), dist_pct=dd[s], sobressinal=os_[s], itae=it[s]) for s in range(100)]
    grava("causa", L)
    # teste causal: trocar só a sequência de congelamentos entre a rede e o PID
    fp = mapa_pid(K); Y, C, _ = simular(f, 100, p, ref, K); Y0, C0, _ = simular(fp, 100, p, ref, K)
    a = dist(simular(f, 100, p, ref, K, modo="imposta", seq=C0)[0], Y0, ref)
    b = dist(simular(fp, 100, p, ref, K, modo="imposta", seq=C)[0], Y0, ref)
    print(f"rede com a sequência do PID: saltos={(a > .1).sum()} max={a.max():.4f}")
    print(f"PID com a sequência da rede: saltos={(b > .1).sum()} max={b.max():.4f}, mesmas redes={int(((b > .1) == (dist(Y, Y0, ref) > .1)).sum())}/100")
    L += [dict(condicao=nm, semente=s, rmse_val=val[s], mudou="", dist_pct=v[s], sobressinal="", itae="") for nm, v in (("rede_seq_pid", a), ("pid_seq_rede", b)) for s in range(100)]
    grava("causa", L)

def largura():
    p, K = MotorParams(), ganhos_ctms(); ref = ref_padrao(p); L = []
    for ativ in ("relu", "tanh"):
        for n in (4, 8, 16, 32):
            ws, val = redes(p, K, 60, 2, n, ativ); f = mapa_redes(ws)
            a = par(p, K, ref, f, 60); b = par(p, K, ref, f, 60, seq_pid=True)
            print(ativ, n, f"val mediana={np.median(val):.5f} saltos={(a[0] > .1).sum()}/60 com sequência do PID={(b[0] > .1).sum()}")
            L.append(dict(ativ=ativ, largura=n, val_mediana=np.median(val), saltos=int((a[0] > .1).sum()), saltos_seq_pid=int((b[0] > .1).sum())))
    grava("largura", L)

def motor(i, n=40):
    r = np.random.default_rng(i)
    p = MotorParams() if i == 0 else MotorParams().scaled(J=r.uniform(.5, 2), b=r.uniform(.6, 1.5), R=r.uniform(.6, 1.5), L=r.uniform(.4, 1.6), K=r.uniform(.7, 1.5))
    g = sintonizar_pid(p); K = [g["Kp"], g["Ki"], g["Kd"]]; ref = ref_padrao(p)
    ws, val = redes(p, K, n, 1); f = mapa_redes(ws)
    a = par(p, K, ref, f, n); b = par(p, K, ref, f, n, seq_pid=True); pico = a[5].max()
    rng = np.random.default_rng(1000 + i); rz = .0125 * ref * rng.normal(size=(600, n)); c = par(p, K, ref, f, n, ruido=rz)
    it0 = itae(a[4], ref)[0]
    return dict(motor=i, pico_V=pico, folga_V=12 - pico, val_mediana=np.median(val), mudou=int(a[1].sum()), saltos=int((a[0] > .1).sum()), saltos_seq_pid=int((b[0] > .1).sum()), saltos_ruido=int((c[0] > .1).sum()), dist_max=a[0].max(), dist_max_seq_pid=b[0].max(), menor_itae_que_pid=int((a[3] < it0).sum()), delta_sobressinal_max=np.abs(a[2] - sobressinal(a[4], ref)[0]).max(), n=n)
def motores():
    a, b = int(sys.argv[2]), int(sys.argv[3])
    L = Parallel(2)(delayed(motor)(i) for i in range(a, b)); grava(f"motores_{a}_{b}", L)
    for l in L: print({k: (round(float(v), 5)) for k, v in l.items()})

def ruido():
    p, K = MotorParams(), ganhos_ctms(); ref = ref_padrao(p); ws, _ = redes(p, K, 100, 1); f = mapa_redes(ws); L = []
    for s in (0, .0001, .0003, .001, .003, .0125):
        R = 20 if s else 1; dd = []; mm = []; dp = []
        for r in range(R):
            z = s * ref * np.random.default_rng(r).normal(size=(600, 1)) * np.ones((1, 100))
            a = par(p, K, ref, f, 100, ruido=z); dd.append(a[0]); mm.append(a[1]); dp.append(par(p, K, ref, f, 100, ruido=z, seq_pid=True)[0])
        dd, mm, dp = map(np.array, (dd, mm, dp))
        L.append(dict(ruido_pct=s * 100, casos=dd.size, mudou_pct=mm.mean() * 100, saltos_pct=(dd > .1).mean() * 100, saltos_seq_pid_pct=(dp > .1).mean() * 100, dist_mediana=np.median(dd), dist_p99=np.quantile(dd, .99))); print(L[-1])
    grava("ruido", L)

def satprof():
    p, K = MotorParams(), ganhos_ctms(); r0 = ref_padrao(p); ws, _ = redes(p, K, 100, 1); f = mapa_redes(ws); L = []
    for nome, kw in {"clamping": {}, "back_0.1": dict(modo="back", Tt=.1), "back_0.5": dict(modo="back", Tt=.5), "back_2": dict(modo="back", Tt=2.)}.items():
        for k in (.8, .9, 1., 1.02, 1.05, 1.1, 1.2, 1.3):
            d = par(p, K, r0 * k, f, 100, **kw)[0]; L.append(dict(antiwindup=nome, ref_rel=k, mediana=np.median(d), max=d.max(), acima_01=int((d > .1).sum())))
        print(nome, [(l["ref_rel"], l["acima_01"], round(l["max"], 3)) for l in L if l["antiwindup"] == nome])
    grava("satprof", L)
globals()[sys.argv[1]]()
