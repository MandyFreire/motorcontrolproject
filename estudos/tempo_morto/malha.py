"""Malha linear com tempo morto: PID, PID dentro do preditor de Smith, robustez e resposta.

Planta (nota, seção 3): G(s) = k*exp(-s*L) / prod(ti*s + 1), amostrada a cada h com segurador de
ordem zero. Os polos são reais e distintos, então G é uma soma de modos de primeira ordem e a
versão discreta é exata, sem aproximar o tempo morto:

    xi[n+1] = ai*xi[n] + (1 - ai)*ri*u[n-d],   ai = exp(-h/ti),   ri = k*prod_j ti/(ti - tj),   d = L/h

Ganhos X = (Kp, Ki, Kd), cada um um vetor com um elemento por candidato.
"""
import numpy as np


class Planta:
    def __init__(self, k, ts, L, h=1.0):
        self.k, self.ts, self.L, self.h = k, tuple(ts), L, h
        self.d = int(round(L / h))
        self.r = np.array([k * np.prod([ti / (ti - tj) for tj in ts if tj != ti]) for ti in ts])
        self.a = np.exp(-h / np.array(ts))

    def rapida(self, w):
        """G sem o tempo morto, na frequência w [rad/s]."""
        z = np.exp(1j * w * self.h)[..., None]
        return (self.r * (1 - self.a) / (z - self.a)).sum(-1)

    def atraso(self, w):
        return np.exp(-1j * w * self.h * self.d)


def pid_freq(X, w, h, Tf):
    """PID discreto igual ao simulado: integral por retângulo e derivada filtrada."""
    Kp, Ki, Kd = (np.asarray(v, float)[..., None] for v in X)
    zi = np.exp(-1j * w * h)
    a = Tf / (Tf + h)
    return Kp + Ki * h / (1 - zi) + Kd * (1 - a) / h * (1 - zi) / (1 - a * zi)


def grade(p, n=3000):
    """Frequências: malha log até Nyquist, com trecho linear para não pular os picos do atraso."""
    wn = np.pi / p.h * 0.9999
    lin = np.linspace(0, min(wn, 60 / max(p.L, p.h)), n)[1:]
    return np.unique(np.r_[np.geomspace(1e-3 / (sum(p.ts) + p.L), wn, n), lin])


def malha_aberta(p, X, w, Tf, smith=None):
    """L(jw). smith: Planta usada como modelo interno (pode ser diferente da planta p)."""
    C = pid_freq(X, w, p.h, Tf)
    if smith is not None:
        C = C / (1 + C * smith.rapida(w) * (1 - smith.atraso(w)))
    return C * p.rapida(w) * p.atraso(w)


def caracteristica(p, X, w, Tf, smith=None):
    """Q(jw) tal que os polos da malha fechada são os zeros de 1 + Q, com Q = C*(F + P) e
    F = G0m*(1 - atraso do modelo). Q só tem o polo do integrador, então a contagem de Nyquist nela
    vale também para o Smith, cujo controlador equivalente pode ser instável."""
    P = p.rapida(w) * p.atraso(w)
    F = 0 if smith is None else smith.rapida(w) * (1 - smith.atraso(w))
    return pid_freq(X, w, p.h, Tf) * (F + P)


def pico(p, X, Tf, smith=None, w=None):
    """Mst = max(max|S|, max|T|), com S = 1/(1+L) e T = L/(1+L)."""
    w = grade(p) if w is None else w
    L = malha_aberta(p, X, w, Tf, smith)
    return np.maximum(np.abs(1 / (1 + L)), np.abs(L / (1 + L))).max(-1)


def responder(p, X, Tf, n, smith=None, ref=1.0, carga=0.0, saida=0.0, ruido=None):
    """Resposta linear, sem saturação, a degraus em t = 0: referência, carga (somada a u) ou saída.
    A derivada olha só a medição. Devolve y e u, (n, candidatos)."""
    Kp, Ki, Kd = (np.atleast_1d(np.asarray(v, float)) for v in X)
    m, h, a = len(Kp), p.h, Tf / (Tf + p.h)
    x = np.zeros((m, len(p.ts)))
    U = np.zeros((n + 1, m))                     # histórico de u, para o tempo morto
    if smith is not None:
        x0, xd = np.zeros((m, len(smith.ts))), np.zeros((m, len(smith.ts)))
    I, D, ant = np.zeros(m), np.zeros(m), np.zeros(m)
    Y = np.zeros((n, m))
    for i in range(n):
        y = x.sum(1) + saida
        Y[i] = y
        v = y if ruido is None else y + ruido[i]
        if smith is not None:                    # soma o que o modelo já sabe que vai chegar
            v = v + x0.sum(1) - xd.sum(1)
        e = ref - v
        D = a * D + (1 - a) * (v - ant) / h
        ant = v
        I = I + Ki * h * e
        U[i] = u = Kp * e + I - Kd * D
        ua = U[i - p.d] if i >= p.d else 0.0
        x = p.a * x + (1 - p.a) * p.r * np.broadcast_to(np.asarray(ua) + (carga if i >= p.d else 0), (m,))[:, None]
        if smith is not None:
            um = U[i - smith.d] if i >= smith.d else np.zeros(m)
            x0 = smith.a * x0 + (1 - smith.a) * smith.r * u[:, None]
            xd = smith.a * xd + (1 - smith.a) * smith.r * um[:, None]
    return Y, U[:n]


def resposta_fft(p, X, Tf, n, smith=None, ref=1.0, carga=0.0, saida=0.0):
    """A mesma resposta linear de responder(), pela transformada z em um círculo de raio pouco maior
    que 1 e FFT inversa. Muito mais rápida, usada na sintonia. Devolve y, (candidatos, n)."""
    N = 2 ** int(np.ceil(np.log2(n * 1.5)))
    rho = 10 ** (8 / N)                                  # repetição do sinal atenuada em 1e-8
    z = rho * np.exp(2j * np.pi * np.arange(N // 2 + 1) / N)
    zi = 1 / z
    Kp, Ki, Kd = (np.asarray(v, float)[..., None] for v in X)
    a, h = Tf / (Tf + p.h), p.h
    Cr = Kp + Ki * h / (1 - zi)                          # a derivada não vê a referência
    C = Cr + Kd * (1 - a) / h * (1 - zi) / (1 - a * zi)
    G = lambda q: (q.r * (1 - q.a) / (z[:, None] - q.a)).sum(-1)
    P = G(p) * zi ** p.d
    F = 0 if smith is None else G(smith) * (1 - zi ** smith.d)
    deg = 1 / (1 - zi)
    fora = P * carga * deg + saida * deg
    u = (Cr * ref * deg - C * fora) / (1 + C * (F + P))
    y = np.fft.irfft(P * u + fora, N, axis=-1)
    return y[..., :n] * rho ** np.arange(n)


def esforco(p, X, Tf, sigma, smith=None):
    """Variação média |du| por amostra causada por ruído branco gaussiano de desvio sigma na medição."""
    w = np.linspace(0, np.pi / p.h, 4001)[1:]
    C = pid_freq(X, w, p.h, Tf)
    if smith is not None:
        C = C / (1 + C * smith.rapida(w) * (1 - smith.atraso(w)))
    H = C / (1 + C * p.rapida(w) * p.atraso(w)) * (1 - np.exp(-1j * w * p.h))
    return np.sqrt(2 / np.pi) * sigma * np.sqrt((np.abs(H) ** 2).mean(-1))


def margem_atraso(p, X, Tf, smith=None, passo=0.01, fim=3.0, pontos=20000):
    """Erro de tempo morto que a malha aguenta, para mais e para menos, em fração de L.
    O modelo interno fica fixo e o tempo morto real anda, em passos, até a malha perder a
    estabilidade pela primeira vez. X: um candidato só. Para mais, a busca para em fim."""
    w = grade(p, pontos)
    X = tuple(np.atleast_1d(v) for v in X)
    C = pid_freq(X, w, p.h, Tf)[0]
    P0 = p.rapida(w)
    F = 0 if smith is None else smith.rapida(w) * (1 - smith.atraso(w))

    def estavel(L):
        return voltas(C * (F + P0 * np.exp(-1j * w * L)), w) == 0
    lim = []
    for s, ultimo in ((1, fim), (-1, 1.0)):
        i, n = 0, int(round(ultimo / passo))
        while i < n and estavel(p.L * (1 + s * (i + 1) * passo)):
            i += 1
        lim.append(i * passo)
    return tuple(lim)


def voltas(Q, w):
    """Voltas de 1 + Q(jw) em torno da origem, de w ~ 0 a Nyquist, dobradas pela simetria. Zero = estável.
    No integrador, Q começa em -j*infinito: a fase de 1 + Q sai de -90 graus e volta a 0."""
    fase = np.unwrap(np.angle(1 + Q))
    return np.round((fase[..., -1] - fase[..., 0] - np.pi / 2) / np.pi).astype(int)
