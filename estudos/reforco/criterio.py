"""A mesma régua do estudo do fuzzy: J, sobressinal <= 5 %, atividade <= a do PID publicado, Ms <= 1,6."""
import numpy as np

from rede import TS, WMAX, pico_sensibilidade, simular
from comparar import sorteio
from leis import PosicaoClamping, simular as simular_leis
from sintonia import GRANDE, MS_MAX, NC, OS_MAX, X_PID, criterio, ensaios_variados


def resumo(W, U, E):
    err = np.abs(E.R - W)
    return {"iae_ref": err[:, :, :NC].sum(2) * TS, "iae_carga": err[:, :, NC:].sum(2) * TS,
            "os": np.maximum(0, (W[:, :, :NC] / E.R[:, :NC]).max(2) - 1) * 100,
            "tv": np.abs(np.diff(U, axis=2, prepend=0.0)).sum(2)}


def base(E):
    return resumo(*simular_leis(PosicaoClamping(X_PID), E), E)


BASE_G = base(GRANDE)


def custo(lei, E=GRANDE, b=BASE_G):
    """J mais as penalidades, igual a sintonia.custo."""
    m = resumo(*simular(lei, E), E)
    J = (criterio(m, b)[2] + 1.0 * np.maximum(0, m["os"].max(1) - OS_MAX)
         + 20 * np.maximum(0, m["tv"].mean(1) / b["tv"].mean() - 1)
         + 20 * np.maximum(0, pico_sensibilidade(lei) - MS_MAX))
    return np.where(np.isfinite(J), J, 1e6)


# 2ª rodada: metade do custo vem de sequências com quatro patamares, subindo e descendo.
SEQ = sorteio(48, 2029)


def iae_tv(W, U, E):
    return np.abs(E.R - W).sum(2) * TS, np.abs(np.diff(U, axis=2, prepend=0.0)).sum(2)


def base_seq(S):
    return iae_tv(*simular_leis(PosicaoClamping(X_PID), S), S)


BASE_S = base_seq(SEQ)


def passagem(W, S):
    """Quanto a velocidade passa do alvo nas subidas e descidas depois da partida, pior ensaio, % da máxima."""
    W, R = W[:, :, 250:].reshape(*W.shape[:2], 3, 250), S.R[:, ::250]
    s = np.sign(np.diff(R, axis=1))
    D = (W[..., :125] - R[:, 1:, None]) * s[:, :, None]
    return np.maximum(0, D.max(3)).max((1, 2)) / WMAX * 100


def custo2(lei, E=GRANDE, b=BASE_G, S=SEQ, bs=BASE_S, passa=None):
    """Metade o custo da 1ª rodada, metade o IAE nas sequências, com o mesmo teto de atividade.
    Com passa, cobra 1 por ponto percentual acima desse limite de passagem do alvo."""
    W, U = simular(lei, S)
    q, tv = iae_tv(W, U, S)
    J = 0.5 * custo(lei, E, b) + 0.5 * ((q / bs[0]).mean(1) + 20 * np.maximum(0, tv.mean(1) / bs[1].mean() - 1))
    if passa is not None:
        J = J + np.maximum(0, passagem(W, S) - passa)
    return np.where(np.isfinite(J), J, 1e6)


# 3ª rodada: a rede não pode passar do alvo mais do que o PID completo de mesmas entradas (pid4_cma2) passa.
PASSA = 2.02                                   # o PID passa 2,013 % em SEQ, então ele continua sendo o ótimo entre os PIDs


def custo3(*a, **k):
    return custo2(*a, passa=PASSA, **k)
