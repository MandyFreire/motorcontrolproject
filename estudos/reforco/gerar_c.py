"""Escreve custo_uno/pesos.h com a rede de 4 entradas da 3ª rodada, em float."""
from pathlib import Path

import numpy as np

from rede import ALFA_D, TM, TS, VMAX, WMAX
from testar import carregar_tudo

f = lambda v: f"{float(v):.9g}" + ("f" if any(c in f"{float(v):.9g}" for c in ".e") else ".0f")
lista = lambda v: "{" + ", ".join(map(f, np.ravel(v))) + "}"


def main():
    r = carregar_tudo()[0]["rede4_clone3"]
    W1 = r.W1[0] / r.sx[:, None]                       # normalização embutida nos pesos
    b1 = r.b1[0, 0] - (r.mx[:, None] * W1).sum(0)
    L = ["// Gerado por gerar_c.py", "#pragma once"]
    L += [f"#define {k} {f(v)}" for k, v in {"ALFA_D": ALFA_D, "TS": TS, "INV_TS": 1 / TS, "VMAX": VMAX, "WMAX": WMAX, "AM": TM / (TM + TS)}.items()]
    L.append("static const float W1[8][4] PROGMEM = {" + ", ".join(lista(c) for c in W1.T) + "};")
    L.append("static const float B1[8] PROGMEM = " + lista(b1) + ";")
    L.append("static const float W2[8] PROGMEM = " + lista(r.W2[0, :, 0] * r.sy) + ";")
    L.append("#define B2 " + f(r.b2[0, 0, 0] * r.sy + r.my))
    (Path(__file__).parent / "custo_uno/pesos.h").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
