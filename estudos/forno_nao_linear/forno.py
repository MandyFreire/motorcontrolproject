"""Forno elétrico com radiação: modelo não linear, equilíbrio e linearização.

Três estados, em kelvin: Te (resistência), T (carga) e Tm (termopar).

    Ce dTe/dt = u*Pmax - sigma*Ge*(Te^4 - T^4)
    C  dT/dt  = sigma*Ge*(Te^4 - T^4) - hA*(T - Ta) - sigma*Gp*(T^4 - Ta^4)
    tm dTm/dt = T - Tm

u em [0, 1] é a fração da potência máxima. O forno não tem resfriamento ativo: u nunca é
negativo. Dedução, unidades e origem de cada valor em nota.md, seções 2 e 3.

Todas as funções aceitam escalares ou vetores numpy (um elemento por forno simulado).
"""
from dataclasses import dataclass, replace

import numpy as np

SIGMA = 5.670374e-8   # constante de Stefan-Boltzmann [W/m2/K4]
K0 = 273.15           # 0 °C em kelvin


@dataclass(frozen=True)
class Forno:
    C: float = 4500.0      # capacidade térmica da carga [J/K]: 7,5 kg x 600 J/kg/K
    Ce: float = 700.0      # capacidade térmica da resistência [J/K]: 1 kg x 700 J/kg/K
    Ge: float = 0.035      # troca resistência-carga, emissividade x área [m2]
    Gp: float = 0.048      # perda por radiação, emissividade x área [m2]
    hA: float = 0.6        # perda por convecção e condução [W/K]
    tm: float = 10.0       # constante de tempo do termopar [s]
    Pmax: float = 8000.0   # potência máxima [W]
    Ta: float = 25.0 + K0  # ambiente [K]
    linear_acoplamento: bool = False  # ablação: troca resistência-carga linear (nota, seção 7)
    linear_perda: bool = False        # ablação: perda linear
    T_ref: float = 550.0 + K0         # ponto em que as versões lineares igualam a não linear

    def com(self, **kw):
        return replace(self, **kw)

    def _g_ref(self):
        """Condutância resistência-carga [W/K] do forno não linear em T_ref (só na ablação)."""
        Te0 = self.com(linear_acoplamento=False, linear_perda=False).equilibrio(self.T_ref)[0]
        return 4 * SIGMA * self.Ge * Te0 ** 3

    # ---- fluxos [W]
    def q_acoplamento(self, Te, T):
        if self.linear_acoplamento:
            return self._g_ref() * (Te - T)
        return SIGMA * self.Ge * (Te ** 4 - T ** 4)

    def q_perda(self, T):
        conv = self.hA * (T - self.Ta)
        if self.linear_perda:
            return conv + 4 * SIGMA * self.Gp * self.T_ref ** 3 * (T - self.Ta)
        return conv + SIGMA * self.Gp * (T ** 4 - self.Ta ** 4)

    def derivadas(self, Te, T, Tm, u, perda_extra=1.0):
        q = self.q_acoplamento(Te, T)
        return ((u * self.Pmax - q) / self.Ce,
                (q - perda_extra * self.q_perda(T)) / self.C,
                (T - Tm) / self.tm)

    # ---- equilíbrio: potência = perda; Te sai do balanço da resistência
    def equilibrio(self, T):
        """Devolve (Te, u) que mantêm a carga em T [K]."""
        P = self.q_perda(T)
        if self.linear_acoplamento:
            Te = T + P / self._g_ref()
        else:
            Te = (T ** 4 + P / (SIGMA * self.Ge)) ** 0.25
        return Te, P / self.Pmax

    # ---- linearização jacobiana em torno do equilíbrio (nota, seção 4)
    def condutancias(self, T):
        """(ge, gT, gL) em W/K: derivadas dos fluxos em relação a Te, a T e da perda em T."""
        Te, _ = self.equilibrio(T)
        if self.linear_acoplamento:
            ge = gT = self._g_ref()
        else:
            ge, gT = 4 * SIGMA * self.Ge * Te ** 3, 4 * SIGMA * self.Ge * T ** 3
        gL = self.hA + 4 * SIGMA * self.Gp * (self.T_ref if self.linear_perda else T) ** 3
        return ge, gT, gL

    def modelo_local(self, T):
        """G(s) = k / ((t1 s + 1)(t2 s + 1)(tm s + 1)), com k em K por unidade de u."""
        ge, gT, gL = self.condutancias(T)
        a2 = self.Ce * self.C / (ge * gL)
        a1 = (self.Ce * (gT + gL) + self.C * ge) / (ge * gL)
        r = np.sqrt(a1 ** 2 - 4 * a2)      # raízes reais: ver nota, seção 4
        t1, t2 = (a1 + r) / 2, 2 * a2 / (a1 + r)
        return {"k": self.Pmax / gL, "t1": t1, "t2": t2, "tm": self.tm}


def limite_estabilidade(m, h):
    """Ku e Tu do modelo local com controle proporcional: fase de -180 graus de
    G(jw)*exp(-jwh/2) (o segurador de ordem zero vale meio período de atraso)."""
    fase = lambda w: (np.arctan(w * m["t1"]) + np.arctan(w * m["t2"]) + np.arctan(w * m["tm"])
                      + w * h / 2)
    lo, hi = 1e-6, 10.0
    for _ in range(200):                     # bisseção em escala log: fase é crescente em w
        w = np.sqrt(lo * hi)
        lo, hi = (w, hi) if fase(w) < np.pi else (lo, w)
    ganho = m["k"] / np.sqrt((1 + (w * m["t1"]) ** 2) * (1 + (w * m["t2"]) ** 2)
                             * (1 + (w * m["tm"]) ** 2))
    return 1 / ganho, 2 * np.pi / w
