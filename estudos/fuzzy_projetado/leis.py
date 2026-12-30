"""Leis de controle do estudo, calculadas em lote.

Todas são incrementais: u[k] = sat(u[k-1] + du). Mudam só na conta de du.

    yf  medição, com filtro opcional de 1ª ordem (Tm = 0 desliga)
    e   = r - yf                                    [rad/s]
    d   = b*(r[k] - r[k-1]) - (yf[k] - yf[k-1])     [rad/s]
    a   = -(df[k] - df[k-1])                        [rad/s²]   df = derivada filtrada de yf

    PID linear     du = Ki*Ts*e + Kp*d + Kd*a
    Sugeno 2       du = F(e, d)        5 x 5 regras
    Sugeno 3       du = F(e, d, a)     5 x 5 x 3 regras

F é um Sugeno de ordem zero: triângulos que se cruzam em 0,5, produto no E e média
ponderada das constantes. As constantes saem em volts, sem escala de saída.
"""
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from motorlib.plant import DCMotor, MotorParams  # noqa: E402
from motorlib.simulate import FRAC_CARGA, FRAC_RUIDO, TS, ref_padrao  # noqa: E402

P0 = MotorParams()
VMAX = P0.v_max
WMAX = VMAX * P0.dc_gain          # velocidade máxima em regime, 1,199 rad/s
AMAX = 5.0                        # fim do universo de a [rad/s²]
SIGMA = FRAC_RUIDO * ref_padrao(P0)
TORQUE = FRAC_CARGA * P0.K * P0.v_max / P0.R
ALFA_D = 2 / 3                    # filtro da derivada, Tf = 2 Ts, igual ao motorlib


def triangulos(x, pico):
    """Célula e peso de x na partição [-WMAX, -pico, 0, pico, WMAX]."""
    s = x < 0
    m = np.minimum(np.abs(x), WMAX)
    fora = m > pico
    t = np.where(fora, (m - pico) / (WMAX - pico), m / pico)
    i = np.where(fora, np.where(s, 0, 3), np.where(s, 1, 2))
    return i, np.where(s, 1 - t, t)


class PIDLinear:
    """Colunas de X: Kp, Ki, Kd, b, Tm."""
    nomes = ["Kp", "Ki", "Kd", "b", "Tm"]

    def __init__(self, X):
        X = np.atleast_2d(np.asarray(X, float))
        self.n = len(X)
        self.Kp, self.Ki, self.Kd, self.b, self.Tm = (X[:, j:j + 1] for j in range(5))

    def du(self, e, d, a):
        return self.Ki * TS * e + self.Kp * d + self.Kd * a

    def ganhos_locais(self):
        return self.Kp[:, 0], self.Ki[:, 0], self.Kd[:, 0]


class Sugeno:
    """Colunas de X (16 para duas entradas, 41 para três):

        0 pe, 1 pd       pico do conjunto "pequeno" de e e de d
        2 Ki1, 3 Ki2     constante das regras (e, d=0): Ki*Ts*pico
        4 Kp1, 5 Kp2     constante das regras (e=0, d): Kp*pico
        6 a 13           desvio das 8 regras cruzadas: c = A + B + (|A| + |B|)*desvio
        14 b, 15 Tm
        16 a 40          Kd de cada par (e, d), só com três entradas

    A base é ímpar, F(-x) = -F(x). Ki1 = Ki2, Kp1 = Kp2 e desvios nulos dão o PI exato.
    """

    def __init__(self, X):
        X = np.atleast_2d(np.asarray(X, float))
        self.n = len(X)
        self.tres = X.shape[1] == 41
        self.X = X
        self.pe, self.pd, self.b, self.Tm = X[:, 0:1], X[:, 1:2], X[:, 14:15], X[:, 15:16]
        w = np.full(self.n, WMAX)
        z = np.zeros(self.n)
        pe, pd = X[:, 0], X[:, 1]
        A = np.stack([-X[:, 3] * TS * w, -X[:, 2] * TS * pe, z, X[:, 2] * TS * pe, X[:, 3] * TS * w], 1)
        B = np.stack([-X[:, 5] * w, -X[:, 4] * pd, z, X[:, 4] * pd, X[:, 5] * w], 1)
        C = A[:, :, None] + B[:, None, :]
        k = 6
        for i in (3, 4):
            for j in (0, 1, 3, 4):
                C[:, i, j] += (np.abs(A[:, i]) + np.abs(B[:, j])) * X[:, k]
                C[:, 4 - i, 4 - j] = -C[:, i, j]
                k += 1
        self.C = C
        self._c = C.reshape(-1)
        if self.tres:
            D = X[:, 16:].reshape(self.n, 5, 5) * AMAX
            self.Cpos = C + D
            self.Cneg = -self.Cpos[:, ::-1, ::-1]
            self._p, self._m = self.Cpos.reshape(-1), self.Cneg.reshape(-1)

    def _bilinear(self, tab, i, j, te, td):
        k = np.arange(self.n)[:, None] * 25 + i * 5 + j
        return ((1 - te) * ((1 - td) * tab[k] + td * tab[k + 1])
                + te * ((1 - td) * tab[k + 5] + td * tab[k + 6]))

    def du(self, e, d, a):
        i, te = triangulos(e, self.pe)
        j, td = triangulos(d, self.pd)
        f0 = self._bilinear(self._c, i, j, te, td)
        if not self.tres:
            return f0
        ta = np.minimum(np.abs(a), AMAX) / AMAX
        fa = np.where(a >= 0, self._bilinear(self._p, i, j, te, td),
                      self._bilinear(self._m, i, j, te, td))
        return (1 - ta) * f0 + ta * fa

    def regras_invertidas(self):
        """Quantos pares de regras vizinhas mandam menos tensão quando e, d ou a cresce."""
        tabs = [self.C, self.Cpos] if self.tres else [self.C]
        v = sum((np.diff(t, axis=ax) < -1e-12).sum((1, 2)) for t in tabs for ax in (1, 2))
        return v + ((self.Cpos - self.C) < -1e-12).sum((1, 2)) if self.tres else v

    def ganhos_locais(self):
        """Derivadas de F em zero. A base ímpar torna o valor único."""
        kd = self.X[:, 16 + 12] if self.tres else np.zeros(self.n)
        return self.X[:, 4], self.X[:, 2], kd


class Mamdani:
    """Fuzzy PI publicado, com a tabela 21 x 21 do motorlib. Colunas: Ke, Kde, Ku.
    partida = True dá a ele o salto inicial que o PID tem (de[0] = r em vez de 0)."""

    def __init__(self, X, tabela, partida=False):
        X = np.atleast_2d(np.asarray(X, float))
        self.n = len(X)
        self.Ke, self.Kde, self.Ku = (X[:, j:j + 1] for j in range(3))
        self.b, self.Tm = np.full((self.n, 1), 1.0 if partida else 0.0), np.zeros((self.n, 1))
        self.t, self.m = np.asarray(tabela).reshape(-1), len(tabela)
        self.passo = (self.t[0], self.m)

    def du(self, e, d, a):
        m = self.m
        fx = (np.clip(self.Ke * e, -1, 1) + 1) * 0.5 * (m - 1)
        fy = (np.clip(self.Kde * d, -1, 1) + 1) * 0.5 * (m - 1)
        i, j = np.minimum(fx.astype(int), m - 2), np.minimum(fy.astype(int), m - 2)
        tx, ty = fx - i, fy - j
        k = i * m + j
        return self.Ku * ((1 - tx) * ((1 - ty) * self.t[k] + ty * self.t[k + 1])
                          + tx * ((1 - ty) * self.t[k + m] + ty * self.t[k + m + 1]))

    def ganhos_locais(self):
        """Inclinação da tabela no centro, na primeira divisão da grade."""
        m, c, h = self.m, self.m // 2, 2 / (self.m - 1)
        T = self.t.reshape(m, m)
        ge, gd = (T[c + 1, c] - T[c, c]) / h, (T[c, c + 1] - T[c, c]) / h
        return ((self.Ku * self.Kde)[:, 0] * gd, (self.Ku * self.Ke)[:, 0] * ge / TS, np.zeros(self.n))


class PosicaoClamping:
    """PID do motorlib, na forma de posição e com o anti-windup dele. Colunas: Kp, Ki, Kd."""

    def __init__(self, X):
        X = np.atleast_2d(np.asarray(X, float))
        self.n = len(X)
        self.Kp, self.Ki, self.Kd = (X[:, j:j + 1] for j in range(3))

    def ganhos_locais(self):
        return self.Kp[:, 0], self.Ki[:, 0], self.Kd[:, 0]


class Ensaios:
    """S ensaios paralelos: motor, referência, carga e ruído próprios de cada um."""

    def __init__(self, motores, R, T, sementes, sigma=SIGMA, quant=0.0, atraso=0):
        S = len(motores)
        self.R, self.T = np.asarray(R, float), np.asarray(T, float)      # (S, N)
        self.S, self.N = self.R.shape
        assert S == self.S
        self.motores = motores
        ms = [DCMotor(m, TS) for m in motores]
        self.A = np.array([m._a for m in ms])
        self.B = np.array([m._b for m in ms])
        self.ruido = np.stack([np.random.default_rng(s).normal(0, 1, self.N) for s in sementes]) * sigma
        self.quant, self.atraso = quant, atraso


def simular(lei, E):
    """Devolve velocidade e tensão, cada uma (candidatos, ensaios, amostras)."""
    n, S, N = lei.n, E.S, E.N
    W, U = np.zeros((n, S, N)), np.zeros((n, S, N))
    w, i, u = np.zeros((n, S)), np.zeros((n, S)), np.zeros((n, S))
    A, B = E.A, E.B
    pos = isinstance(lei, PosicaoClamping)
    fila = [np.zeros((n, S))] * E.atraso
    integ, df, r1 = np.zeros((n, S)), np.zeros((n, S)), np.zeros(S)
    if not pos:
        am = lei.Tm / (lei.Tm + TS)
    for k in range(N):
        y = w + E.ruido[:, k]
        if E.quant:
            y = np.round(y / E.quant) * E.quant
        r = E.R[:, k]
        if pos:
            y1 = y if k == 0 else y1
            df = ALFA_D * df + (1 - ALFA_D) * (y - y1) / TS
            y1 = y
            e = r - y
            novo = integ + e * TS
            v = lei.Kp * e + lei.Ki * novo - lei.Kd * df
            trava = ((v > VMAX) & (e > 0)) | ((v < -VMAX) & (e < 0))
            integ = np.where(trava, integ, novo)
            v = np.where(trava, lei.Kp * e + lei.Ki * integ - lei.Kd * df, v)
            u = np.clip(v, -VMAX, VMAX)
        else:
            yf = y + 0 * u if k == 0 else am * yf + (1 - am) * y
            y1 = yf if k == 0 else y1
            dy = yf - y1
            y1 = yf
            dn = ALFA_D * df + (1 - ALFA_D) * dy / TS
            u = np.clip(u + lei.du(r - yf, lei.b * (r - r1) - dy, df - dn), -VMAX, VMAX)
            df, r1 = dn, r
        U[:, :, k], W[:, :, k] = u, w
        if E.atraso:
            fila.append(u)
            ua = fila.pop(0)
        else:
            ua = u
        w, i = (A[:, 0, 0] * w + A[:, 0, 1] * i + B[:, 0, 0] * ua + B[:, 0, 1] * E.T[:, k],
                A[:, 1, 0] * w + A[:, 1, 1] * i + B[:, 1, 0] * ua + B[:, 1, 1] * E.T[:, k])
    return W, U


_wg = np.geomspace(0.05, np.pi / TS * 0.999, 400)
_z = np.exp(1j * _wg * TS)


def _planta_freq(p=P0):
    m = DCMotor(p, TS)
    a, b = np.array(m._a), np.array(m._b)[:, 0]
    det = (_z - a[0, 0]) * (_z - a[1, 1]) - a[0, 1] * a[1, 0]
    return ((_z - a[1, 1]) * b[0] + a[0, 1] * b[1]) / det


_G = _planta_freq()


def pico_sensibilidade(lei, G=_G, atraso=0):
    """max|1/(1+L)| da malha linearizada em zero, no tempo discreto."""
    kp, ki, kd = (g[:, None] for g in lei.ganhos_locais())
    zi = 1 / _z
    filtro = 1.0
    if hasattr(lei, "Tm"):
        am = lei.Tm / (lei.Tm + TS)
        filtro = (1 - am) / (1 - am * zi)
    C = kp + ki * TS / (1 - zi) + kd * (1 - ALFA_D) * (1 - zi) / TS / (1 - ALFA_D * zi)
    return np.max(np.abs(1 / (1 + C * filtro * G * zi**atraso)), axis=1)
