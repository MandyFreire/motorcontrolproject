"""A conclusão depende das escolhas? Uso: python sensibilidade.py (cerca de 1 min, 4 núcleos).

robustez: refaz a sintonia com Mst de 1,3 a 2,2, em L = 240 e 960 s.
livre:    refaz sem o limite de sobressinal e sem o termo de esforço, com Mst <= 1,6.
Os pesos do critério são os de resultados/ganhos.json. Gera resultados/sensibilidade.json.
"""
import json
from concurrent.futures import ProcessPoolExecutor

from sintonia import AQUI, LEIS, otimizar, relatorio


def um(tipo, L, lei, mst):
    q = next(d["pesos"] for d in json.loads((AQUI / "resultados" / "ganhos.json").read_text()) if d["L"] == L)
    kw = {"w_du": 0.0, "os_max": 1e9} if tipo == "livre" else {}
    x, J = otimizar(L, lei, q, mst=mst, **kw)
    return {"tipo": tipo, "Mst_max": mst, **relatorio(L, lei, list(map(float, x)), J, q)}


if __name__ == "__main__":
    casos = [("robustez", L, lei, m) for L in (960, 240) for m in (1.3, 1.4, 1.6, 1.8, 2.0, 2.2) for lei in LEIS]
    casos += [("livre", L, lei, 1.6) for L in (960, 240, 60) for lei in LEIS]
    with ProcessPoolExecutor(4) as ex:
        out = list(ex.map(um, *zip(*casos)))
    (AQUI / "resultados" / "sensibilidade.json").write_text(json.dumps(out, indent=1) + "\n")
    for d in out:
        print(f"{d['tipo']:9s} L={d['L']:4d} Mst<={d['Mst_max']} {d['lei']:12s} J={d['J']:.3f} OS={d['sobressinal']:.1f} "
              f"margem=+{d['margem_mais']:.2f}/-{d['margem_menos']:.2f} du={d['du']:.4f}")
