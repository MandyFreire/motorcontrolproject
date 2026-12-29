"""Uma única lei PID e quatro formas de escolher os ganhos.

A lei é a do motorlib (derivada na medição com filtro, integração condicional), com duas
diferenças: os ganhos podem mudar a cada amostra, e por isso o integrador guarda a parcela
Ki*integral(e) já em unidade de u, para a troca de Ki não dar tranco (nota, seção 5.4).

Cada escalonador é uma função ganhos(e, de, y) -> (Kp, Ki, Kd). Aceita escalares ou vetores.
"""
import numpy as np

TS = 1.0          # período de amostragem [s]
TF = 10.0         # filtro da derivada [s]
PONTOS = np.array([250.0, 550.0, 850.0])   # pontos da tabela [°C], centro de cada faixa


# ------------------------------------------------------------------ SIMC (nota, seção 5.1)
def simc(m, tc, h=TS):
    """PID pela regra SIMC, da forma série para a paralela."""
    tau2 = m["t2"] + m["tm"] / 2                    # regra da metade
    theta = m["tm"] / 2 + h / 2
    Kc = m["t1"] / (m["k"] * (tc + theta))
    tI = np.minimum(m["t1"], 4 * (tc + theta))
    tD = tau2
    return Kc * (1 + tD / tI), Kc / tI, Kc * tD


# ------------------------------------------------------------------ escalonadores
def fixo(Kp, Ki, Kd):
    return lambda e, de, y: (Kp, Ki, Kd)


def interp(y, xs, tab):
    """Interpolação linear com extremos presos. tab: (n,) ou (n, lote)."""
    pos = np.clip((y - xs[0]) / (xs[1] - xs[0]), 0, len(xs) - 1)
    i = np.minimum(pos.astype(int) if hasattr(pos, "astype") else int(pos), len(xs) - 2)
    f = pos - i
    if tab.ndim == 1:
        return tab[i] * (1 - f) + tab[i + 1] * f
    c = np.arange(tab.shape[1])
    return tab[i, c] * (1 - f) + tab[i + 1, c] * f


def tabela(Kp, Ki, Kd, xs=PONTOS):
    Kp, Ki, Kd = map(np.asarray, (Kp, Ki, Kd))
    return lambda e, de, y: (interp(y, xs, Kp), interp(y, xs, Ki), interp(y, xs, Kd))


def fuzzy_T(Kp, Ki, Kd, xs=PONTOS):
    """Fuzzy Sugeno de ordem zero na temperatura: um conjunto triangular por ponto da tabela,
    uma regra por ponto "se T é Mi então ganhos = gi", média ponderada. Dá exatamente a tabela."""
    Kp, Ki, Kd = map(np.asarray, (Kp, Ki, Kd))
    d = xs[1] - xs[0]

    def ganhos(e, de, y):
        yc = np.clip(y, xs[0], xs[-1])
        mu = np.array([np.maximum(0.0, 1 - np.abs(yc - c) / d) for c in xs])
        s = mu.sum(0)
        return tuple((mu * (g if g.ndim > 1 or mu.ndim == 1 else g[:, None])).sum(0) / s
                     for g in (Kp, Ki, Kd))
    return ganhos


# Regras de Zhao, Tomizuka e Isaka (1993). Linhas: e = NB..PB. Colunas: de = NB..PB.
_KP = np.array([list(l) for l in ("BBBBBBB", "SBBBBBS", "SSBBBSS", "SSSBSSS",
                                  "SSBBBSS", "SBBBBBS", "BBBBBBB")]) == "B"
_KD = np.array([list(l) for l in ("SSSSSSS", "BBSSSBB", "BBBSBBB", "BBBBBBB",
                                  "BBBSBBB", "BBSSSBB", "SSSSSSS")]) == "B"
_AL = np.array([[int(c) for c in l] for l in ("2222222", "3322233", "4332334", "5433345",
                                              "4332334", "3322233", "2222222")])


def zhao(Ku, Tu, Se, Sde):
    """Fuzzy sobre (e, de). Cada parâmetro é um número, ou uma função de y no caso que vê a temperatura.
    Entradas com 7 triângulos em [-1, 1]; saídas em singletons (S = 0, B = 1, alfa = 2 a 5)."""
    kp_t, kd_t, al_t = _KP.astype(float), _KD.astype(float), _AL.astype(float)

    def surf(t, i, j, fi, fj):
        return ((1 - fi) * (1 - fj) * t[i, j] + fi * (1 - fj) * t[i + 1, j]
                + (1 - fi) * fj * t[i, j + 1] + fi * fj * t[i + 1, j + 1])

    def ganhos(e, de, y):
        ku, tu, se, sde = (p(y) if callable(p) else p for p in (Ku, Tu, Se, Sde))
        pe = (np.clip(e / se, -1, 1) + 1) * 3
        pd = (np.clip(de / sde, -1, 1) + 1) * 3
        i = np.minimum(np.asarray(pe).astype(int), 5)
        j = np.minimum(np.asarray(pd).astype(int), 5)
        fi, fj = pe - i, pd - j
        Kp = ku * (0.32 + 0.28 * surf(kp_t, i, j, fi, fj))
        Kd = ku * tu * (0.08 + 0.07 * surf(kd_t, i, j, fi, fj))
        return Kp, Kp ** 2 / (surf(al_t, i, j, fi, fj) * Kd), Kd
    return ganhos
