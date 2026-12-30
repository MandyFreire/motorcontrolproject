"""Leis treináveis, em lote: rede de uma camada escondida (ReLU) e o PID como caso linear.

Forma de posição, com o filtro da derivada e o anti-windup do motorlib:

    entradas "3"   x = [e, ∫e, d]              a rede publicada (3-8-1, 41 parâmetros)
    entradas "4"   x = [r, yf, ∫e, df]         as entradas do PID completo (4-8-1, 49 parâmetros)
    v = lei(x)     u = sat(v)                  o integrador congela se v satura e o erro empurra

O PID é a mesma lei sem camada escondida:
    "3"   v = Kp*e + Ki*∫e - Kd*d              "4"   v = Kp*(b*r - yf) + Ki*∫e - Kd*df
"""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "fuzzy_projetado"))
from leis import ALFA_D, TS, VMAX, WMAX, _G, _z  # noqa: E402

TM = 0.10                                      # filtro da medição com 4 entradas, o do PID completo
RES = AQUI / "resultados"
NH = 8


class Rede:
    """X: uma linha por candidato, [W1 (n_in x 8), b1 (8), W2 (8), b2]. Entradas e saída normalizadas."""

    def __init__(self, X, norma):
        X = np.atleast_2d(np.asarray(X, float))
        self.n, self.norma = len(X), norma
        self.mx, self.sx, self.my, self.sy = (np.asarray(norma[k], float) for k in ("mx", "sx", "my", "sy"))
        ni = self.ni = len(self.mx)
        self.W1 = X[:, :ni * NH].reshape(-1, ni, NH)
        self.b1 = X[:, None, ni * NH:(ni + 1) * NH]
        self.W2 = X[:, (ni + 1) * NH:(ni + 2) * NH, None]
        self.b2 = X[:, None, -1:]

    def saida(self, x):
        h = np.maximum(0.0, (x - self.mx) / self.sx @ self.W1 + self.b1)
        return (h @ self.W2 + self.b2)[..., 0] * self.sy + self.my

    def gradiente(self, x):
        """d(saida)/d(entrada), (candidatos, pontos, entradas)."""
        ativo = ((x - self.mx) / self.sx @ self.W1 + self.b1) > 0
        return np.einsum("pih,pkh,ph->pki", self.W1, ativo, self.W2[..., 0]) * self.sy / self.sx


class Linear:
    """X: [Kp, Ki, Kd] ou [Kp, Ki, Kd, b]."""

    def __init__(self, X):
        X = np.atleast_2d(np.asarray(X, float))
        self.n = len(X)
        kp, ki, kd = X[:, 0], X[:, 1], X[:, 2]
        g = [kp, ki, -kd] if X.shape[1] == 3 else [kp * X[:, 3], -kp, ki, -kd]
        self.g = np.stack(g, 1)[:, :, None]
        self.ni = len(g)

    def saida(self, x):
        return (x @ self.g)[..., 0]

    def gradiente(self, x):
        return np.broadcast_to(self.g[:, None, :, 0], (self.n, x.shape[-2], self.ni))


def simular(lei, E, guardar=False):
    """Velocidade e tensão (candidatos, ensaios, amostras). Com guardar=True, também as entradas e v."""
    n, S, N = lei.n, E.S, E.N
    W, U = np.zeros((n, S, N)), np.zeros((n, S, N))
    w, i, integ, df = (np.zeros((n, S)) for _ in range(4))
    x = np.zeros((n, S, lei.ni))
    A, B = E.A, E.B
    am = TM / (TM + TS) if lei.ni == 4 else 0.0
    fila, extra = [np.zeros((n, S))] * E.atraso, []
    for k in range(N):
        y = w + E.ruido[:, k]
        if E.quant:
            y = np.round(y / E.quant) * E.quant
        yf = y if k == 0 else am * yf + (1 - am) * y
        y1 = yf if k == 0 else y1
        df = ALFA_D * df + (1 - ALFA_D) * (yf - y1) / TS
        y1 = yf
        r = E.R[:, k]
        e = r - yf
        novo = integ + e * TS
        j = 1 if lei.ni == 3 else 2                 # posição da integral
        if j == 1:
            x[..., 0], x[..., 2] = e, df
        else:
            x[..., 0], x[..., 1], x[..., 3] = r, yf, df
        x[..., j] = novo
        v = lei.saida(x)
        trava = ((v > VMAX) & (e > 0)) | ((v < -VMAX) & (e < 0))
        if trava.any():
            x[..., j] = np.where(trava, integ, novo)
            v = np.where(trava, lei.saida(x), v)
        integ = x[..., j].copy()
        u = np.clip(v, -VMAX, VMAX)
        if guardar:
            extra.append((x.copy(), v.copy()))
        W[:, :, k], U[:, :, k] = w, u
        if E.atraso:
            fila.append(u)
            u = fila.pop(0)
        w, i = (A[:, 0, 0] * w + A[:, 0, 1] * i + B[:, 0, 0] * u + B[:, 0, 1] * E.T[:, k],
                A[:, 1, 0] * w + A[:, 1, 1] * i + B[:, 1, 0] * u + B[:, 1, 1] * E.T[:, k])
    return (W, U, extra) if guardar else (W, U)


_integ = np.linspace(-1, 3, 401)


def pico_sensibilidade(lei, fracoes=(0.3, 2 / 3, 0.9)):
    """Maior |1/(1+L)| da lei linearizada nos equilíbrios sem carga dessas referências."""
    pior = np.zeros(lei.n)
    for f in fracoes:
        r, alvo = f * WMAX, f * VMAX
        x = np.zeros((lei.n, 401, lei.ni))
        j = 1 if lei.ni == 3 else 2
        if lei.ni == 4:
            x[..., 0] = x[..., 1] = r
        x[..., j] = _integ
        k = np.abs(lei.saida(x) - alvo).argmin(1)
        g = lei.gradiente(x)[np.arange(lei.n), k]
        kp, ki, kd = (g[:, 0], g[:, 1], -g[:, 2]) if lei.ni == 3 else (-g[:, 1], g[:, 2], -g[:, 3])
        zi = 1 / _z
        am = TM / (TM + TS) if lei.ni == 4 else 0.0
        C = (kp[:, None] + ki[:, None] * TS / (1 - zi)
             + kd[:, None] * (1 - ALFA_D) * (1 - zi) / TS / (1 - ALFA_D * zi)) * (1 - am) / (1 - am * zi)
        pior = np.maximum(pior, np.abs(1 / (1 + C * _G)).max(1))
    return pior


def rede_publicada():
    p = json.loads((AQUI.parents[1] / "results/ctms/mlp_pesos.json").read_text())
    x = np.concatenate([np.ravel(p[k]) for k in ("W1", "b1", "W2", "b2")])
    return x, {"mx": p["x_mean"], "sx": p["x_std"], "my": p["y_mean"], "sy": p["y_std"]}


def norma_np(n):
    return {k: np.asarray(v, float) for k, v in n.items()}
