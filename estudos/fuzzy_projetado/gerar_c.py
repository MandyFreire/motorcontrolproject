"""Grava custo_uno/ganhos.h com os ganhos ajustados."""
from pathlib import Path

from comparar import carregar
from leis import ALFA_D, AMAX, TS, VMAX, WMAX


def f(v):
    return f"{float(v):.9g}f" if "." in f"{float(v):.9g}" or "e" in f"{float(v):.9g}" else f"{float(v):.1f}f"


def tab(T):
    if T.ndim == 1:
        return "{" + ", ".join(f(v) for v in T) + "}"
    return "{" + ",\n ".join(tab(t) for t in T) + "}"


def main():
    import numpy as np
    leis = carregar()
    L = ["// Gerado por gerar_c.py", "#pragma once"]
    d = {"ALFA_D": ALFA_D, "INV_TS": 1 / TS, "VMAX": VMAX, "WMAX": WMAX, "AMAX": AMAX, "INV_AMAX": 1 / AMAX}
    p = leis["pid_g"]
    d |= {"PID_KITS": p.Ki[0, 0] * TS, "PID_KP": p.Kp[0, 0], "PID_KD": p.Kd[0, 0], "PID_B": p.b[0, 0],
          "PID_AM": p.Tm[0, 0] / (p.Tm[0, 0] + TS)}
    for s, k in (("S2", "sugeno2_g"), ("S3", "sugeno3_g")):
        q = leis[k]
        pe, pd = q.pe[0, 0], q.pd[0, 0]
        d |= {f"{s}_PE": pe, f"{s}_IPE": 1 / pe, f"{s}_IFE": 1 / (WMAX - pe), f"{s}_PD": pd, f"{s}_IPD": 1 / pd,
              f"{s}_IFD": 1 / (WMAX - pd), f"{s}_B": q.b[0, 0], f"{s}_AM": q.Tm[0, 0] / (q.Tm[0, 0] + TS)}
    L += [f"#define {k} {f(v)}" for k, v in d.items()]
    L.append("static const float S2_C[5][5] PROGMEM = " + tab(leis["sugeno2_g"].C[0]) + ";")
    q = leis["sugeno3_g"]
    L.append("static const float S3_C[3][5][5] PROGMEM = " + tab(np.stack([q.Cneg[0], q.C[0], q.Cpos[0]])) + ";")
    (Path(__file__).parent / "custo_uno/ganhos.h").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
