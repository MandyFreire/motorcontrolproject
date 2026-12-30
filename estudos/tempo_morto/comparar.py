"""Testes no forno NÃO LINEAR com tempo morto, com os ganhos de resultados/ganhos.json.

Uso: python comparar.py. Cerca de 1 min com 4 núcleos. Grava em resultados/: degraus.csv, porta.csv,
erro_atraso.csv, fornos.csv, faixas.csv, margens.csv, series.npz e resumo.md.
"""
import csv
import json
from concurrent.futures import ProcessPoolExecutor

from sintonia import AQUI, ATRASOS, LEIS, TF, W_DU, medir, planta  # primeiro: ajusta o caminho

import numpy as np

from controle import simc
from forno import K0, Forno
from forno_atraso import indices, simular
from malha import caracteristica, grade, margem_atraso, pico, voltas

RES = AQUI / "resultados"
ANTIGO = json.loads((AQUI.parent / "forno_nao_linear" / "resultados" / "ganhos.json").read_text())["pid_medio"]["x"]
G = {(d["L"], d["lei"]): d for d in json.loads((RES / "ganhos.json").read_text())}
NOMES = ("PID sem refazer a sintonia", "Smith com os ganhos sem tempo morto", *LEIS, "PID pela regra SIMC")


def pid_simc(L):
    """SIMC à mão (nota, seção 5): tempo morto efetivo L + tm/2 + Ts/2 e tc igual a ele."""
    m = Forno().modelo_local(550 + K0)
    th = L + m["tm"] / 2 + 0.5
    # simc() soma tm/2 + h/2 ao tc: com tc = th + L ela divide por tc_final + th = 2*th
    return simc(m, th + L)


def controlador(nome, L):
    """(Kp, Ki, Kd) e o modelo interno do Smith, se houver."""
    if nome == "PID sem refazer a sintonia":
        return ANTIGO, None
    if nome == "Smith com os ganhos sem tempo morto":
        return ANTIGO, planta(L)
    if nome == "PID pela regra SIMC":
        return list(map(float, pid_simc(L))), None
    d = G[L, nome]
    return [d["Kp"], d["Ki"], d["Kd"]], None if nome == "PID" else planta(L)


def dur(L):
    return int(4000 + 9 * L)


def nominal(L):
    """Degraus, porta entreaberta e margens, com o tempo morto igual ao do modelo."""
    f, n, deg, por, fai, mar, ser = Forno(), dur(L), [], [], [], [], {}
    for nome in NOMES:
        X, sm = controlador(nome, L)
        p = planta(L)
        A = np.array(X)[:, None]
        w = grade(p, 20000)
        est = voltas(caracteristica(p, A, w, TF, sm), w)[0] == 0
        mais, menos = margem_atraso(p, A, TF, sm) if est else (np.nan, np.nan)
        r, d, _, du = (float(v[0]) for v in medir(p, A, "PID" if sm is None else "Smith"))
        q = G[L, "PID"]["pesos"]
        mar.append({"L": L, "controlador": nome, "estavel": int(est), "Mst": float(pico(p, A, TF, sm)[0]) if est else np.nan,
                    "margem_mais": mais, "margem_menos": menos, "J": q[0] * r + q[1] * d + W_DU * du if est else np.nan})
        for a, b in ((500, 600), (200, 300), (800, 900)):
            T, u = simular(f, X, L, float(b), float(a), n, sm)
            i = {k: float(v[0]) for k, v in indices(T, b, a).items()}
            (deg if a == 500 else fai).append({"L": L, "controlador": nome, "de": a, "para": b, **i})
            if a == 500:
                ser[f"degrau|{L}|{nome}"] = np.c_[T[::5, 0], u[::5, 0]]
        T, u = simular(f, X, L, 550.0, 550.0, n, sm, perda=np.where(np.arange(n) >= 100, 1.3, 1.0))
        por.append({"L": L, "controlador": nome, **{k: float(v[0]) for k, v in indices(T, 550, 0, 1.0, 100).items()}})
        ser[f"porta|{L}|{nome}"] = np.c_[T[::5, 0], u[::5, 0]]
    return deg, por, fai, mar, ser


def erro_atraso(L):
    """O tempo morto real muda, o controlador não sabe. Degrau 500->600."""
    out, fr = [], np.array([0.5, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5])
    for nome in NOMES:
        X, sm = controlador(nome, L)
        T, _ = simular(Forno(), X, np.round(fr * L).astype(int), 600.0, 500.0, dur(L), sm)
        i = indices(T, 600, 500)
        out += [{"L": L, "controlador": nome, "real_sobre_modelo": float(a), **{k: float(v[j]) for k, v in i.items()}}
                for j, a in enumerate(fr)]
    return out


def fornos(L, m=200):
    """200 fornos com C, Ce, Ge, Gp, hA, tm e tempo morto sorteados em ±25 %, com ruído de 0,5 °C."""
    rng = np.random.default_rng(7)
    s = rng.uniform(0.75, 1.25, (7, m))
    b = Forno()
    f = b.com(**{c: getattr(b, c) * s[i] for i, c in enumerate(("C", "Ce", "Ge", "Gp", "hA", "tm"))})
    out = []
    for nome in NOMES:
        X, sm = controlador(nome, L)
        T, _ = simular(f, X, np.round(L * s[6]).astype(int), 600.0, 500.0, dur(L), sm, ruido=0.5)
        i = indices(T, 600, 500)
        out += [{"L": L, "controlador": nome, "forno": j, **{k: float(v[j]) for k, v in i.items()}} for j in range(m)]
    return out


def gravar(nome, linhas):
    with open(RES / nome, "w", newline="", encoding="utf-8") as a:
        w = csv.DictWriter(a, list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in d.items()} for d in linhas)


def num(v, c=0):
    if v != v:
        return "instável"
    return "não acomoda" if v == np.inf else f"{v:,.{c}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def tabela(linhas, campo, c=0, chave="L", nomes=NOMES):
    ks = sorted({d[chave] for d in linhas})
    t = ["| Controlador | " + " | ".join(num(k, 0 if chave == "L" else 2) for k in ks) + " |", "|---" * (len(ks) + 1) + "|"]
    for n in nomes:
        v = {d[chave]: d[campo] for d in linhas if d["controlador"] == n}
        t.append(f"| {n} | " + " | ".join(num(v[k], c) for k in ks) + " |")
    return "\n".join(t)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        ff = {L: ex.submit(fornos, L) for L in (960, 240, 60)}
        fn = {L: ex.submit(nominal, L) for L in sorted(ATRASOS, reverse=True)}
        fe = {L: ex.submit(erro_atraso, L) for L in (960, 240, 60)}
        N = [fn[L].result() for L in ATRASOS]
        E = [d for L in (60, 240, 960) for d in fe[L].result()]
        F = [d for L in (60, 240, 960) for d in ff[L].result()]
    deg, por, fai, mar = ([d for n in N for d in n[i]] for i in range(4))
    for nome, l in (("degraus.csv", deg), ("porta.csv", por), ("faixas.csv", fai), ("margens.csv", mar),
                    ("erro_atraso.csv", E), ("fornos.csv", F)):
        gravar(nome, l)
    np.savez_compressed(RES / "series.npz", **{k: v.astype(np.float32) for n in N for k, v in n[4].items()})
    md = ["# Resultados do forno com tempo morto", "Gerado por `comparar.py`. Colunas: tempo morto em segundos."]
    for t, l, c, k in (("Critério J no modelo linear", mar, "J", 2), ("Mst no modelo linear", mar, "Mst", 2),
                       ("Aumento de tempo morto que a malha aguenta (fração, busca até 3)", mar, "margem_mais", 2),
                       ("Redução de tempo morto que a malha aguenta (fração, 1 = toda)", mar, "margem_menos", 2),
                       ("500→600 °C, acomodação em ±2 °C (s)", deg, "acomodacao", 0), ("500→600 °C, sobressinal (°C)", deg, "sobressinal", 1),
                       ("500→600 °C, IAE (°C·s)", deg, "IAE", 0), ("Porta a 550 °C, IAE (°C·s)", por, "IAE", 0),
                       ("Porta a 550 °C, maior desvio (°C)", por, "desvio", 1), ("Porta a 550 °C, volta a ±1 °C (s)", por, "acomodacao", 0)):
        md += [f"## {t}", tabela(l, c, k)]
    for a in (200, 800):
        s = [d for d in fai if d["de"] == a]
        md += [f"## {a}→{a + 100} °C, acomodação em ±2 °C (s)", tabela(s, "acomodacao"),
               f"## {a}→{a + 100} °C, sobressinal (°C)", tabela(s, "sobressinal", 1)]
    for L in (60, 240, 960):
        s = [d for d in E if d["L"] == L]
        md += [f"## Tempo morto real diferente do modelo, L = {L} s, IAE", tabela(s, "IAE", chave="real_sobre_modelo"),
               f"## Tempo morto real diferente do modelo, L = {L} s, oscilação no fim (°C)", tabela(s, "oscila", 1, "real_sobre_modelo")]
    md += ["## 200 fornos, ±25 % em tudo", "| L (s) | Controlador | IAE mediano | IAE no percentil 95 | sobressinal acima de 10 °C | oscilando no fim (mais de 10 °C) |", "|---|---|---|---|---|---|"]
    for L in (60, 240, 960):
        for n in NOMES:
            s = [d for d in F if d["L"] == L and d["controlador"] == n]
            i = np.array([d["IAE"] for d in s])
            md.append(f"| {L} | {n} | {num(np.median(i))} | {num(np.percentile(i, 95))} | {sum(d['sobressinal'] > 10 for d in s)} | {sum(d['oscila'] > 10 for d in s)} |")
    (RES / "resumo.md").write_text("\n\n".join(md).replace("|\n\n|", "|\n|") + "\n", encoding="utf-8")
