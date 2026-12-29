"""Simulação em lote: muitos fornos e controladores de uma vez, passo RK4 de 1 s.

Entradas e saídas em °C. A referência e as perturbações são funções do tempo.
"""
import numpy as np

from controle import TF, TS
from forno import K0


def simular(f, ganhos, r, T0, n, ruido=0.0, seed=0, perda=None, potencia=None, lote=None):
    """f: Forno (campos podem ser vetores). r: vetor (n,) ou (n, lote) [°C]. T0: início [°C].
    perda, potencia: fator por amostra (1 = normal). Devolve dict com T, u, (Kp, Ki, Kd)."""
    r = np.asarray(r, float)
    lote = lote or (r.shape[1] if r.ndim == 2 else 1)
    um = np.ones(lote)
    T = (T0 + K0) * um
    Te, u0 = f.equilibrio(T)
    Tm = T.copy()
    I = np.clip(u0, 0, 1) * um               # começa em regime: integrador já na potência certa
    d = np.zeros(lote)
    y_ant = e_ant = None
    a = TF / (TF + TS)
    rng = np.random.default_rng(seed)
    ru = rng.normal(0, 1, n)[:, None] * ruido   # mesmo ruído para todos os controladores
    out = {k: np.zeros((n, lote)) for k in ("T", "u", "Kp", "Ki", "Kd")}
    for k in range(n):
        y = Tm - K0 + ru[k]
        e = r[k] - y
        if y_ant is None:
            y_ant, e_ant = y, e
        d = a * d + (1 - a) * (y - y_ant) / TS
        Kp, Ki, Kd = ganhos(e, -d, y)        # variação do erro = -derivada filtrada da medição
        y_ant, e_ant = y, e
        I_novo = I + Ki * e * TS
        bruto = Kp * e + I_novo - Kd * d
        trava = ((bruto > 1) & (e > 0)) | ((bruto < 0) & (e < 0))
        I = np.where(trava, I, I_novo)
        u = np.clip(Kp * e + I - Kd * d, 0, 1)
        for nome, v in (("T", T - K0), ("u", u), ("Kp", Kp), ("Ki", Ki), ("Kd", Kd)):
            out[nome][k] = v
        ue = u * (1.0 if potencia is None else potencia[k])
        p = 1.0 if perda is None else perda[k]
        s = (Te, T, Tm)
        k1 = f.derivadas(*s, ue, p)
        k2 = f.derivadas(*(x + TS / 2 * q for x, q in zip(s, k1)), ue, p)
        k3 = f.derivadas(*(x + TS / 2 * q for x, q in zip(s, k2)), ue, p)
        k4 = f.derivadas(*(x + TS * q for x, q in zip(s, k3)), ue, p)
        Te, T, Tm = (x + TS / 6 * (q1 + 2 * q2 + 2 * q3 + q4)
                     for x, q1, q2, q3, q4 in zip(s, k1, k2, k3, k4))
    return out


def indices(T, r, faixa=0.02, delta=None):
    """IAE [K.s], ISE [K2.s], ITAE [K.s2], sobressinal [% do degrau] e acomodação [s]
    (última saída da faixa de 2 % do degrau; inf se não acomodou). r constante."""
    n = len(T)
    t = np.arange(n)[:, None] * TS
    e = r - T
    delta = np.abs(r - T[0]) if delta is None else delta
    sinal = np.sign(r - T[0])
    fora = np.abs(e) > faixa * delta
    ult = np.where(fora.any(0), n - 1 - fora[::-1].argmax(0), -1)
    return {"IAE": np.abs(e).sum(0) * TS, "ISE": (e ** 2).sum(0) * TS,
            "ITAE": (t * np.abs(e)).sum(0) * TS,
            "OS": np.maximum(0, (-e * sinal).max(0)) / delta * 100,
            "ts": np.where(ult == n - 1, np.inf, (ult + 1) * TS)}


def iae_minimo(f, T0, r, n=20000):
    """Menor IAE possível numa subida: potência máxima até a carga chegar à referência e erro
    zero depois. Nenhum controlador faz menos (nota, seção 6.1)."""
    T = (T0 + K0) * np.ones(1)
    Te, _ = f.equilibrio(T)
    iae = 0.0
    dt = TS / 10
    for _ in range(int(n / dt)):
        if T[0] - K0 >= r:
            break
        iae += (r - (T[0] - K0)) * dt
        k1 = f.derivadas(Te, T, T, 1.0)
        k2 = f.derivadas(Te + dt / 2 * k1[0], T + dt / 2 * k1[1], T, 1.0)
        Te, T = Te + dt * k2[0], T + dt * k2[1]
    return iae
