"""Testes das políticas prontas, em ensaios que não entraram no treino. Grava resultados/*.csv e resumo.md."""
import csv
import json

import numpy as np

from criterio import GRANDE, X_PID, base, criterio, resumo
from comparar import carregar, sorteio
from leis import P0, SIGMA, TORQUE, WMAX, Ensaios, simular as simular_leis
from rede import RES, TS, Linear, Rede, pico_sensibilidade, rede_publicada, simular
from sintonia import ensaios, ensaios_variados, montar as montar_f
from treino import montar

NOMES = {
    "pid_pub": "PID publicado", "rede_pub": "Rede publicada (clone)",
    "pid3_cma": "PID, otimizador", "pid3_rl": "PID, reforço", "rede3_clone": "Rede, clone + reforço", "rede3_zero": "Rede, reforço do zero",
    "pid4_cma": "PID completo, otimizador", "pid4_rl": "PID completo, reforço",
    "clone4": "Rede completa, só clone", "rede4_clone": "Rede completa, clone + reforço", "rede4_zero": "Rede completa, reforço do zero",
    "pid3_cma2": "PID, otimizador, 2ª rodada", "rede3_clone2": "Rede, clone + reforço, 2ª rodada", "rede3_zero2": "Rede, reforço do zero, 2ª rodada",
    "pid4_cma2": "PID completo, otimizador, 2ª rodada", "clone42": "Rede completa, só clone, 2ª rodada",
    "rede4_clone2": "Rede completa, clone + reforço, 2ª rodada", "rede4_zero2": "Rede completa, reforço do zero, 2ª rodada",
    "rede4_clone3": "Rede completa, clone + reforço, 3ª rodada", "rede4_zero3": "Rede completa, reforço do zero, 3ª rodada",
    "pid_g": "PID completo do estudo do fuzzy", "sugeno3_g": "Fuzzy do estudo anterior",
    "pid_inc2": "PID completo incremental, 2ª rodada", "sugeno3_inc2": "Fuzzy reajustado, 2ª rodada",
}
FUZZY = ("pid_g", "sugeno3_g", "pid_inc2", "sugeno3_inc2")


def carregar_tudo():
    pol = json.loads((RES / "politicas.json").read_text())
    L = {"pid_pub": Linear(X_PID), "rede_pub": Rede(*rede_publicada())}
    for k, v in pol.items():
        r = min(v.values(), key=lambda q: q["J"])              # melhor semente no ajuste, sem ver o teste
        L[k] = montar(r)
        if k in ("rede4_clone", "rede4_clone2"):
            L[k.replace("rede4_clone", "clone4")] = Rede(r["x0"], r["norma"])
    f = carregar()
    L |= {k: f[k] for k in FUZZY[:2]}
    rival = json.loads((RES / "rival.json").read_text())
    L |= {k: montar_f(b, min(rival[k].values(), key=lambda r: r["J"])["x"]) for k, b in (("pid_inc2", "pid_g"), ("sugeno3_inc2", "sugeno3_g"))}
    return {k: L[k] for k in NOMES if k in L}, pol


def rodar(k, lei, E):
    return simular_leis(lei, E) if k in FUZZY else simular(lei, E)


def iae(k, lei, E):
    W, U = rodar(k, lei, E)
    return np.abs(E.R - W)[0].sum(1) * TS, np.abs(np.diff(U[0], axis=1, prepend=0.0)).sum(1), W[0]


def gravar(arq, cab, linhas):
    with open(RES / arq, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows([[f"{v:.6g}" if isinstance(v, float) else v for v in l] for l in linhas])


def md(t, cab, linhas):
    return "\n".join([f"### {t}", "", "| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(l) + " |" for l in linhas]) + "\n"


def main():
    L, pol = carregar_tudo()
    T = ["# Resultados do treino por reforço", "", "Simulação. Gerado por `testar.py`. O PID publicado vale 1.", ""]

    def bloco(t, arq, E):
        b, out = base(E), []
        for k, l in L.items():
            m = resumo(*rodar(k, l, E), E)
            jr, jc, j = (float(q[0]) for q in criterio(m, b))
            out.append([k, j, jr, jc, float(m["os"].max()), float(m["tv"].mean() / b["tv"].mean())])
        gravar(arq, ["politica", "J", "iae_ref", "iae_carga", "sobressinal_max", "atividade"], out)
        T.append(md(t, ["Controlador", "J", "Erro na referência", "Erro com carga", "Sobressinal máx. (%)", "Atividade"],
                    [[NOMES[o[0]], *[f"{v:.3f}" if i != 3 else f"{v:.1f}" for i, v in enumerate(o[1:])]] for o in out]))

    bloco("48 ensaios de escolha", "ajuste.csv", GRANDE)
    bloco("Motor nominal, 20 sementes novas de ruído, referências de 30, 67 e 90 %", "nominal.csv", ensaios(sementes=range(900, 920)))
    bloco("Sem ruído", "sem_ruido.csv", ensaios(sementes=[1], sigma=0.0))
    bloco("Ruído 4 vezes maior", "ruido_4x.csv", ensaios(sementes=range(900, 920), sigma=4 * SIGMA))
    bloco("Medição quantizada em 2 % e 1 amostra de atraso", "quantizado.csv", ensaios(sementes=range(900, 920), quant=0.02 * 2 / 3 * WMAX, atraso=1))

    E = sorteio(1000, 8484)
    g, q, tv, so = np.random.default_rng(0), {}, {}, {}
    for k, l in L.items():
        q[k], tv[k], W = iae(k, l, E)
        so[k] = (W[:, :125].max(1) / E.R[:, 0] - 1) * 100

    def par(a, b):
        l = np.log(q[a] / q[b])
        lo, hi = np.exp(np.percentile([g.choice(l, len(l)).mean() for _ in range(2000)], [2.5, 97.5]))
        return float(np.exp(l.mean())), float(lo), float(hi), int((l < 0).sum())

    linhas = [[k, *par(k, "pid_pub"), float(tv[k].mean() / tv["pid_pub"].mean()), int((so[k] > 5).sum())] for k in L]
    gravar("motores.csv", ["politica", "razao_iae", "ic_inf", "ic_sup", "ganha_em", "atividade", "partidas_acima_5pct"], linhas)
    T.append(md("1.000 motores e sequências sorteados", ["Controlador", "Razão de IAE para o PID publicado (IC 95 %)", "Ganha em", "Atividade", "Partidas acima de 5 %"],
                [[NOMES[l[0]], f"{l[1]:.3f} ({l[2]:.3f} a {l[3]:.3f})", str(l[4]), f"{l[5]:.3f}", str(l[6])] for l in linhas]))
    V = ensaios_variados(1000, 8485)                           # mesmas manobras da 1ª rodada, motores novos
    qv = {k: iae(k, l, V)[0] for k, l in L.items()}
    linhas = []
    for k in L:
        a = [np.log(qv[k] / qv[c]) for c in ("pid_pub", "pid4_cma")]
        linhas.append([k, *[float(np.exp(x.mean())) for x in a], int((a[1] < 0).sum())])
    gravar("motores_partida.csv", ["politica", "razao_pid_pub", "razao_pid4_cma", "ganha_do_pid4_cma"], linhas)
    T.append(md("1.000 motores novos, só partida do zero e carga", ["Controlador", "Razão para o PID publicado", "Razão para o PID completo", "Ganha do PID completo em"],
                [[NOMES[l[0]], f"{l[1]:.3f}", f"{l[2]:.3f}", str(l[3])] for l in linhas]))
    pares = [*[("rede4_clone3", b) for b in ("rede_pub", "clone42", "pid4_cma2", "pid_inc2", "sugeno3_inc2", "sugeno3_g", "rede4_clone2", "rede4_zero3")],
             ("rede3_clone2", "rede_pub"), ("rede3_clone2", "pid3_cma2"), ("rede3_clone2", "pid4_cma2"), ("rede3_clone2", "rede3_zero2"), ("rede4_clone2", "rede_pub"),
             ("rede4_clone2", "clone42"), ("rede4_clone2", "pid4_cma2"), ("rede4_clone2", "rede4_zero2"), ("rede4_clone2", "pid_inc2"), ("rede4_clone2", "sugeno3_inc2"), ("sugeno3_inc2", "pid_inc2"), ("rede4_clone2", "sugeno3_g"), ("rede4_clone2", "pid_g"), ("rede4_clone2", "rede4_clone"),
             ("rede3_clone", "rede_pub"), ("rede3_clone", "pid3_cma"), ("rede3_clone", "pid4_cma"), ("rede4_clone", "clone4"), ("rede4_clone", "pid4_cma"), ("rede4_clone", "pid_g"),
             ("rede4_clone", "sugeno3_g"), ("rede3_clone", "rede3_zero"), ("rede4_clone", "rede4_zero"), ("pid4_rl", "pid4_cma")]
    linhas = [[a, b, *par(a, b)] for a, b in pares if a in L and b in L]
    gravar("pares.csv", ["a", "b", "razao_iae", "ic_inf", "ic_sup", "a_ganha_em"], linhas)
    T.append(md("Par a par nos mesmos 1.000", ["Razão de IAE", "Média geométrica (IC 95 %)", "O primeiro ganha em"],
                [[f"{NOMES[l[0]]} / {NOMES[l[1]]}", f"{l[2]:.3f} ({l[3]:.3f} a {l[4]:.3f})", str(l[5])] for l in linhas]))

    # cada semente contra o PID de mesmas entradas
    linhas = []
    for k in ("rede3_clone", "rede3_zero", "rede4_clone", "rede4_zero", "pid3_rl", "pid4_rl", "rede3_clone2", "rede3_zero2", "rede4_clone2", "rede4_zero2", "rede4_clone3", "rede4_zero3"):
        for s, r in sorted(pol.get(k, {}).items()):
            a = iae(k, montar(r), E)[0]
            ref = k.split("_")[0].replace("rede", "pid") + "_cma" + ("2" if k[-1] in "23" else "")
            linhas.append([k, s, float(r.get("inicio", np.nan)), r["J"], float(np.exp(np.log(a / q[ref]).mean())), int((a < q[ref]).sum())])
    gravar("sementes.csv", ["politica", "semente", "custo_inicial", "J_ajuste", "razao_iae_teste", "ganha_em"], linhas)
    T.append(md("Cada semente contra o PID de mesmas entradas", ["Política", "Semente", "Custo no início", "Custo no fim", "Razão de IAE no teste", "Ganha em (de 1.000)"],
                [[NOMES[l[0]], l[1], f"{l[2]:.2f}", f"{l[3]:.3f}", f"{l[4]:.3f}", str(l[5])] for l in linhas]))

    # em que trecho cada um ganha: 4 patamares de 2,5 s, carga nova no meio de cada um
    passo = np.diff(np.concatenate([np.zeros((E.S, 1)), E.R[:, ::250]], 1), axis=1)
    linhas = []
    for k in ("pid_inc2", "pid4_cma2", "rede4_clone", "rede3_clone2", "rede4_clone2", "rede4_clone3", "rede4_zero3", "sugeno3_inc2"):
        e = np.abs(E.R - rodar(k, L[k], E)[0][0]).reshape(E.S, 4, 250) * TS
        a, c = e[:, :, :125].sum(2), e[:, :, 125:].sum()
        linhas.append([k, *map(float, (a[:, 0].sum(), a[:, 1:][passo[:, 1:] > 0].sum(), a[:, 1:][passo[:, 1:] < 0].sum(), c))])
    b = linhas[0][1:]
    linhas = [[l[0], *[x / y for x, y in zip(l[1:], b)]] for l in linhas]
    gravar("trechos.csv", ["politica", "partida", "subidas", "descidas", "cargas"], linhas)
    T.append(md(f"Erro por trecho, PID completo incremental da 2ª rodada = 1 (peso de cada trecho: {', '.join(f'{x / sum(b):.0%}' for x in b)})",
                ["Controlador", "Partida", "Subidas", "Descidas", "Mudanças de carga"], [[NOMES[l[0]], *[f"{v:.2f}" for v in l[1:]]] for l in linhas]))
    # quanto cada um passa do alvo nas subidas e descidas, em % da velocidade máxima, com o ruído do ensaio
    linhas = []
    for k in ("pid_pub", "pid_inc2", "pid4_cma2", "rede3_clone2", "rede4_clone2", "rede4_clone3", "rede4_zero3", "sugeno3_inc2"):
        D = (rodar(k, L[k], E)[0][0] - E.R).reshape(E.S, 4, 250)[:, 1:, :125]
        s = np.sign(passo[:, 1:])
        p = np.maximum(0, (D * s[:, :, None]).max(2)) / WMAX * 100
        linhas.append([k, *[float(f(p[s == z])) for z in (1, -1) for f in (np.mean, lambda v: np.percentile(v, 95), np.max)]])
    gravar("passagem.csv", ["politica"] + [f"{a}_{b}" for a in ("sobe", "desce") for b in ("media", "p95", "max")], linhas)
    T.append(md("Quanto passa do alvo depois da partida, em % da velocidade máxima", ["Controlador", "Subidas, média / 95 % / máx.", "Descidas, média / 95 % / máx."],
                [[NOMES[l[0]], " / ".join(f"{v:.1f}" for v in l[1:4]), " / ".join(f"{v:.1f}" for v in l[4:])] for l in linhas]))
    linhas = []
    for fr in (0.3, 0.67, 0.9):                               # ganhos locais da rede em regime
        x = np.zeros((1, 4001, 4))
        x[..., 0] = x[..., 1] = fr * WMAX
        x[..., 2] = np.linspace(-1, 3, 4001)
        i = np.abs(L["rede4_clone3"].saida(x)[0] - 12 * fr).argmin()
        gr = L["rede4_clone3"].gradiente(x[:, [i]])[0, 0]
        linhas.append([fr, *map(float, (gr[0], -gr[1], gr[2], -gr[3]))])
    p4 = L["pid4_cma2"].g.ravel()
    linhas.append(["PID completo", *map(float, (p4[0], -p4[1], p4[2], -p4[3]))])
    gravar("ganhos_locais.csv", ["referencia", "na_referencia", "Kp", "Ki", "Kd"], linhas)
    T.append(md("Ganhos locais da rede completa da 3ª rodada, em regime", ["Ponto", "Na referência", "Kp", "Ki", "Kd"], [[str(l[0]), *[f"{v:.1f}" for v in l[1:]]] for l in linhas]))

    # quantas iterações até empatar com o melhor PID de mesmas entradas
    linhas = []
    for k in ("rede3_clone", "rede3_zero", "rede4_clone", "rede4_zero", "rede3_clone2", "rede3_zero2", "rede4_clone2", "rede4_zero2", "rede4_clone3", "rede4_zero3"):
        alvo = min(r["J"] for r in pol[k.split("_")[0].replace("rede", "pid") + "_cma" + ("2" if k[-1] in "23" else "")].values())
        its = [next((t for t, c in r["curva"] if c <= alvo), None) for _, r in sorted(pol[k].items())]
        linhas.append([k, alvo, " ".join("nunca" if i is None else str(i) for i in its)])
    gravar("iteracoes.csv", ["politica", "J_do_pid", "iteracoes_por_semente"], linhas)
    T.append(md("Iterações até igualar o PID ótimo de mesmas entradas", ["Política", "Custo do PID", "Por semente"], [[NOMES[l[0]], f"{l[1]:.3f}", l[2]] for l in linhas]))

    # fora do que o treino mostrou
    n, nt = 20, 800
    t = np.arange(nt) * TS
    casos = {}
    casos["giro ao contrário (−60 %)"] = (np.where(t < 4, 0.6, -0.6) * WMAX, np.zeros(nt), slice(400, 800))
    casos["carga de 16 % (treino até 8 %), a 50 %"] = (np.full(nt, 0.5 * WMAX), np.where(t < 4, 0, 3.2 * TORQUE), slice(400, 800))
    casos["referência de 4 % (treino a partir de 10 %)"] = (np.full(nt, 0.04 * WMAX), np.zeros(nt), slice(0, 800))
    linhas = []
    for k, l in L.items():
        v = []
        for R, Tq, f in casos.values():
            Ex = Ensaios([P0] * n, np.tile(R, (n, 1)), np.tile(Tq, (n, 1)), range(7000, 7000 + n))
            W, _ = rodar(k, l, Ex)
            W0, _ = simular(L["pid_pub"], Ex)
            v += [float(np.abs(Ex.R - W)[0][:, f].sum() / np.abs(Ex.R - W0)[0][:, f].sum()),
                  float(np.abs(Ex.R - W)[0][:, -100:].mean() / abs(R[-1]) * 100)]
        linhas.append([k, *v])
    gravar("fora_da_faixa.csv", ["politica"] + [f"{a}_{b}" for a in ("reverso", "carga16", "ref4") for b in ("iae_rel", "erro_final_pct")], linhas)
    T.append(md("Fora da faixa do treino: IAE em relação ao PID publicado e erro no último segundo", ["Controlador", *casos],
                [[NOMES[l[0]], *[f"{l[1 + 2 * i]:.2f} / {l[2 + 2 * i]:.1f} %" for i in range(3)]] for l in linhas]))
    T.append(md("Ms local, pior de três referências", ["Controlador", "Ms"], [[NOMES[k], f"{pico_sensibilidade(l)[0]:.2f}"] for k, l in L.items() if k not in FUZZY]))
    (RES / "resumo.md").write_text("\n".join(T))
    print("\n".join(T))


if __name__ == "__main__":
    main()
