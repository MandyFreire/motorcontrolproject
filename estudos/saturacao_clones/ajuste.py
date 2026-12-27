"""A solução (back-calculation + cobertura) depende de Tt? 10 motores novos (40 a 49), 40 redes. python ajuste.py"""
import os; os.environ["OMP_NUM_THREADS"] = "1"
import warnings; warnings.filterwarnings("ignore")
from solucao import *
def um(i, Tt, n=40):
    p = motor_params(i); r0 = ref_padrao(p); K = G[str(i)]["original"]; f = mapa_redes([treinar(*coletar_modo(p, K, "back", Tt=Tt, extra=8), s)[0] for s in range(n)]); o = []
    for k in (1., 1.1, 1.2, 1.3, 1.4):
        Y = simular(f, n, p, r0 * k, K, modo="back", Tt=Tt)[0]; Y0 = simular(mapa_pid(K), 1, p, r0 * k, K, modo="back", Tt=Tt)[0]; Yc = simular(mapa_pid(K), 1, p, r0 * k, K)[0]
        d = dist(Y, Y0, r0 * k); o.append((i, Tt, k, int((d > .1).sum()), d.max(), itae(Y0, r0 * k)[0] / itae(Yc, r0 * k)[0]))
    return o
if __name__ == "__main__":
    L = sum(Parallel(4)(delayed(um)(i, T) for i in range(40, 50) for T in (.1, .25, .5, 1., 2.)), [])
    with open("resultados/ajuste_tt.csv", "w", newline="") as h: w = csv.writer(h); w.writerow(["motor", "Tt", "ref_rel", "saltos", "dist_max", "itae_pid_rel"]); w.writerows(L)
    for T in (.1, .25, .5, 1., 2.): print(T, [(k, sum(l[3] for l in L if l[1] == T and l[2] == k), round(max(l[4] for l in L if l[1] == T and l[2] == k), 3), round(float(np.median([l[5] for l in L if l[1] == T and l[2] == k])), 3)) for k in (1., 1.1, 1.2, 1.3, 1.4)])
