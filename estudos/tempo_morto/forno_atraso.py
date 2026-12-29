"""Forno NÃO LINEAR com tempo morto entre a potência pedida e a que chega, controlado por PID ou
PID com preditor de Smith. Passo RK4 de 1 s, em lote. Temperaturas em °C.

O modelo interno do preditor é linear (o forno linearizado em 550 °C). Só a diferença entre as duas
saídas dele entra na conta, por isso ele não precisa conhecer o ponto de operação.
"""
import numpy as np

from sintonia import TF
from forno import K0

TS = 1.0


def simular(f, X, atraso, r, T0, n, modelo=None, ruido=0.0, seed=0, perda=None):
    """X: (Kp, Ki, Kd), escalares ou (lote,). atraso: amostras, escalar ou (lote,).
    modelo: Planta interna do Smith, ou None. perda: fator da perda por amostra.
    Devolve T e u pedidos, (n, lote)."""
    lote = np.broadcast(np.asarray(X[0]), np.asarray(f.C), np.asarray(atraso)).size
    Kp, Ki, Kd = X
    d = np.broadcast_to(np.asarray(atraso, int), (lote,))
    T = np.full(lote, T0 + K0, float)
    Te, u0 = f.equilibrio(T)
    Tm = T.copy()
    I, D, ant = u0 * np.ones(lote), np.zeros(lote), None
    H = np.empty((n, lote))                          # potência pedida, para o tempo morto
    a = TF / (TF + TS)
    ru = np.random.default_rng(seed).normal(0, 1, n) * ruido
    if modelo is not None:
        m, x0, xd = modelo, 0.0, 0.0
    sT, col = np.empty((n, lote)), np.arange(lote)
    for k in range(n):
        sT[k] = T - K0
        v = Tm - K0 + ru[k]
        if modelo is not None:
            v = v + np.sum(x0, -1) - np.sum(xd, -1)
        ant = v if ant is None else ant
        D = a * D + (1 - a) * (v - ant) / TS
        ant, e = v, r - v
        novo = I + Ki * e * TS
        bruto = Kp * e + novo - Kd * D
        trava = ((bruto > 1) & (e > 0)) | ((bruto < 0) & (e < 0))
        I = np.where(trava, I, novo)
        H[k] = u = np.clip(Kp * e + I - Kd * D, 0, 1)
        j = k - d
        ue = np.where(j >= 0, H[np.maximum(j, 0), col], u0)
        if modelo is not None:                       # variação de u em torno do valor inicial
            um = H[k - m.d] - u0 if k >= m.d else np.zeros(lote)
            x0 = m.a * x0 + (1 - m.a) * m.r * (u - u0)[:, None]
            xd = m.a * xd + (1 - m.a) * m.r * um[:, None]
        p = 1.0 if perda is None else perda[k]
        s = (Te, T, Tm)
        k1 = f.derivadas(*s, ue, p)
        k2 = f.derivadas(*(x + TS / 2 * q for x, q in zip(s, k1)), ue, p)
        k3 = f.derivadas(*(x + TS / 2 * q for x, q in zip(s, k2)), ue, p)
        k4 = f.derivadas(*(x + TS * q for x, q in zip(s, k3)), ue, p)
        Te, T, Tm = (x + TS / 6 * (q1 + 2 * q2 + 2 * q3 + q4) for x, q1, q2, q3, q4 in zip(s, k1, k2, k3, k4))
    return sT, H


def indices(T, r, T0, faixa=2.0, de=0):
    """IAE [°C.s], maior desvio contra r [°C], sobressinal [°C] e última saída de ±faixa [s]."""
    e = r - T[de:]
    s = np.sign(r - T0) or 1.0
    fora = np.abs(e) > faixa
    n = len(e)
    ult = np.where(fora.any(0), n - fora[::-1].argmax(0), 0)
    return {"IAE": np.abs(e).sum(0) * TS, "desvio": np.abs(e).max(0), "sobressinal": np.maximum(0, (-e * s).max(0)),
            "acomodacao": np.where(ult >= n, np.inf, ult * TS), "oscila": np.ptp(T[-2000:], axis=0)}
