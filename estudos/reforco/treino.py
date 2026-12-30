"""Treino por reforço no simulador, com exploração nos parâmetros (PGPE, Sehnke e colegas, 2010).

A cada iteração:
    1. sorteia 32 motores, referências e cargas novos
    2. sorteia 32 direções eps e testa a política com theta + eps e theta - eps nos mesmos ensaios
    3. a recompensa é -custo, vista só pelo resultado do ensaio (sem gradiente do modelo do motor)
    4. gradiente = média de (posto(+) - posto(-)) * eps / sigma, passo com Adam

Na 2ª rodada (nomes com 2 no fim) entram também motores com subidas e descidas de referência.
Na 3ª, o custo ganha um limite de quanto a velocidade passa do alvo depois da partida.
São 3 sementes por caso, e 8 para a rede na 1ª rodada.
A cada 10 iterações a política média é avaliada nos 48 ensaios do ajuste do PID. Fica a melhor.

    python treino.py              todos os casos, do zero
    python treino.py rede3_clone  um caso, só as sementes que faltam
    python treino.py falta        tudo o que ainda não está em resultados/politicas.json
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

from criterio import X_PID, base, base_seq, custo, custo2, custo3, ensaios_variados, sorteio
from rede import NH, RES, WMAX, Linear, Rede, norma_np, rede_publicada, simular
from otimizador import cma

ITER, DIRECOES, MOTORES = 600, 32, 32
CUSTO = {1: custo, 2: custo2, 3: custo3}
K = WMAX / 12
LIM = {"pid3": [(0, 20 / K), (0, 60 / K), (0, 1 / K)], "pid4": [(0, 20 / K), (0, 60 / K), (0, 1 / K), (0, 1.5)]}


def escala_rede(x, ni):
    """Tamanho do passo por camada: raiz da média quadrática dos pesos da camada."""
    s = np.zeros_like(x)
    for a, b in ((0, ni * NH), (ni * NH, (ni + 1) * NH), ((ni + 1) * NH, (ni + 2) * NH), ((ni + 2) * NH, len(x))):
        s[a:b] = max(np.sqrt(np.mean(x[a:b]**2)), 0.1)
    return s


def pgpe(faz, x0, escala, semente, passo=0.02, sigma=0.05, limite=None, iteracoes=ITER, rodada=1):
    g = np.random.default_rng(semente)
    z, m, v = np.zeros(len(x0)), np.zeros(len(x0)), np.zeros(len(x0))
    para_x = lambda q: x0 + q * escala if limite is None else np.clip(x0 + q * escala, *limite)
    melhor, curva = (np.inf, x0), []
    for t in range(iteracoes + 1):
        if t % 10 == 0:
            c = float(CUSTO[rodada](faz(para_x(z)))[0])
            curva.append([t, c])
            if c < melhor[0]:
                melhor = (c, para_x(z).copy())
        f = 1 - 0.9 * t / iteracoes                    # passo e exploração caem até 10 %
        E = ensaios_variados(MOTORES, int(g.integers(1 << 31)))
        eps = g.standard_normal((DIRECOES, len(x0)))
        cand = np.concatenate([z + f * sigma * eps, z - f * sigma * eps])
        if rodada == 1:
            r = -custo(faz(para_x(cand)), E, base(E))
        else:                                          # mais 16 motores com subidas e descidas
            S = sorteio(MOTORES // 2, int(g.integers(1 << 31)))
            r = -CUSTO[rodada](faz(para_x(cand)), E, base(E), S, base_seq(S))
        posto = np.argsort(np.argsort(r)) / (2 * DIRECOES - 1) - 0.5
        grad = ((posto[:DIRECOES] - posto[DIRECOES:])[:, None] * eps).mean(0)
        m, v = 0.9 * m + 0.1 * grad, 0.99 * v + 0.01 * grad**2
        z = z + f * passo * (m / (1 - 0.9**(t + 1))) / (np.sqrt(v / (1 - 0.99**(t + 1))) + 1e-8)
    return melhor[1], melhor[0], curva


def clonar(x_pid, semente, rodada=1):
    """Clone 4-8-1 do PID completo, com a receita de motorlib/ml.py: dados em malha fechada, LBFGS."""
    from sklearn.neural_network import MLPRegressor
    _, _, ex = simular(Linear(x_pid), ensaios_variados(20, 700 + semente), guardar=True)
    if rodada > 1:
        ex += simular(Linear(x_pid), sorteio(10, 800 + semente), guardar=True)[2]
    X, y = np.concatenate([a[0] for a, _ in ex]), np.concatenate([b[0] for _, b in ex])
    n = {"mx": X.mean(0), "sx": X.std(0), "my": y.mean(), "sy": y.std()}
    reg = MLPRegressor(hidden_layer_sizes=(NH,), solver="lbfgs", max_iter=5000, tol=1e-10, random_state=semente)
    reg.fit((X - n["mx"]) / n["sx"], (y - n["my"]) / n["sy"])
    x = np.concatenate([reg.coefs_[0].ravel(), reg.intercepts_[0], reg.coefs_[1].ravel(), reg.intercepts_[1]])
    return x, {k: np.asarray(q).tolist() for k, q in n.items()}


def tarefa(a):
    nome, s = a
    fam, modo = nome.split("_")
    rod = int(modo[-1]) if modo[-1].isdigit() else 1
    modo, sufixo = modo.rstrip("23"), "2" if rod > 1 else ""      # o PID da 2ª rodada já cumpre o limite da 3ª
    if modo == "cma":                                  # referência: o ajuste usado no estudo do fuzzy
        x0 = np.array(X_PID + [1.0])[:3 if fam == "pid3" else 4]
        f = lambda X: CUSTO[rod](Linear(X))
        x, _, _ = cma(f, LIM[fam], x0, 0.2, s, 150, 32)
        x, c, _ = cma(f, LIM[fam], x, 0.1, s + 100, 150, 32)
        return nome, s, {"x": list(map(float, x)), "J": c}
    if fam.startswith("pid"):
        x0 = np.array([X_PID[0], X_PID[1], 0.5, 1.0])[:3 if fam == "pid3" else 4]
        x, c, cv = pgpe(Linear, x0, np.array([15.0, 30.0, 2.0, 0.5])[:len(x0)], s, limite=np.array(LIM[fam]).T)
        return nome, s, {"x": list(map(float, x)), "J": c, "curva": cv}
    x0, norma = rede_publicada()
    if fam == "rede4":
        ref = json.loads((RES / "politicas.json").read_text())["pid4_cma" + sufixo]
        x0, norma = clonar(min(ref.values(), key=lambda r: r["J"])["x"], s, rod)
    inicio = float(CUSTO[rod](Rede(x0, norma))[0])
    if modo == "zero":                                 # mesma rede e normalização, pesos sorteados
        ni, g = len(norma["mx"]), np.random.default_rng(50 + s)
        lim = np.sqrt(6 / (ni + NH))                   # Glorot, como no scikit-learn
        x0 = np.concatenate([g.uniform(-lim, lim, (ni + 1) * NH), g.uniform(-lim, lim, NH + 1)])
        inicio = float(CUSTO[rod](Rede(x0, norma))[0])
    x, c, cv = pgpe(lambda X: Rede(X, norma_np(norma)), x0, escala_rede(x0, len(norma["mx"])), s, rodada=rod)
    return nome, s, {"x": list(map(float, x)), "J": c, "inicio": inicio, "x0": list(map(float, x0)), "norma": norma, "curva": cv}


def montar(r):
    return Rede(r["x"], norma_np(r["norma"])) if "norma" in r else Linear(r["x"])


CASOS = [["pid3_cma", "pid4_cma"], ["pid3_rl", "pid4_rl", "rede3_clone", "rede3_zero", "rede4_clone", "rede4_zero"],
         ["pid3_cma2", "pid4_cma2"], ["rede3_clone2", "rede3_zero2", "rede4_clone2", "rede4_zero2"],
         ["rede4_clone3", "rede4_zero3"]]

if __name__ == "__main__":
    arq = RES / "politicas.json"
    for etapa in CASOS:
        feito = json.loads(arq.read_text()) if arq.exists() else {}
        nomes = [c for c in etapa if sys.argv[1:] in ([], ["falta"]) or c in sys.argv[1:]]
        with Pool(4) as p:
            for nome, s, r in p.imap_unordered(tarefa, [(c, s) for c in nomes for s in (range(1, 9) if c.startswith("rede") and c[-1] not in "23" else range(1, 4))
                                                       if not (sys.argv[1:] and str(s) in feito.get(c, {}))]):
                tudo = json.loads(arq.read_text()) if arq.exists() else {}
                tudo.setdefault(nome, {})[str(s)] = r
                tmp = arq.with_suffix(".tmp")          # troca atômica: outro processo pode estar lendo
                tmp.write_text(json.dumps(tudo))
                tmp.replace(arq)
                print(f"{nome:12s} semente {s}  início {r.get('inicio', np.nan):9.3f}  J = {r['J']:.4f}", flush=True)
