"""Refaz a sintonia mudando uma escolha por vez, para ver se a conclusão depende dela.

    python sensibilidade.py peso          peso do esforço de controle 3 e 30, no lugar de 10
    python sensibilidade.py ablacao       forno com um dos dois efeitos da radiação linearizado

Grava resultados/sens_<nome>.json. Cerca de 4 min cada em 4 núcleos.
"""
import json
import sys

from forno import Forno
from sintonia import AQUI, tudo

VARIANTES = {
    "peso": {"esforco_3": dict(w_tv=3.0), "esforco_30": dict(w_tv=30.0)},
    "ablacao": {"so_perda_nao_linear": dict(f=Forno(linear_acoplamento=True), leis=("pid",)),
                "so_acoplamento_nao_linear": dict(f=Forno(linear_perda=True), leis=("pid",)),
                "tudo_linear": dict(f=Forno(linear_perda=True, linear_acoplamento=True),
                                    leis=("pid",))}}

if __name__ == "__main__":
    nome = sys.argv[1]
    saida = {v: tudo(sementes=(1,), **kw) for v, kw in VARIANTES[nome].items()}
    (AQUI / "resultados" / f"sens_{nome}.json").write_text(json.dumps(saida, indent=1) + "\n")
    for v, g in saida.items():
        for n in g:
            if n.endswith(("todas", "tabela")):
                print(v, n, "J =", round(g[n]["J"], 3), "IAE/min", [round(q, 2) for q in g[n]["iae_rel"]],
                      "OS", [round(q, 1) for q in g[n]["sobressinal_pct"]])
