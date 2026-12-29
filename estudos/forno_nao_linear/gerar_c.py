"""Escreve custo_uno/ganhos.h a partir de resultados/ganhos.json, para medir no Arduino Uno."""
import json

from controle import _AL, _KD, _KP, PONTOS, TF, TS
from sintonia import AQUI

g = json.loads((AQUI / "resultados" / "ganhos.json").read_text())
v = lambda xs: "{" + ", ".join(f"{float(x):.8e}f" for x in xs) + "}"
mat = lambda n, t: f"static const uint8_t {n}[7][7] PROGMEM = {{" + ", ".join(
    "{" + ", ".join(str(int(c)) for c in l) + "}" for l in t) + "};"
L = ["// Gerado por gerar_c.py a partir de resultados/ganhos.json. Não editar à mão.", "#pragma once",
     f"#define TS_S {TS}f", f"#define TF_S {TF}f", f"#define T_INI {PONTOS[0]}f",
     f"#define T_PASSO {PONTOS[1] - PONTOS[0]}f",
     f"static const float FIXO[3] = {v(g['pid_todas']['x'])};",
     f"static const float ZHAO[4] = {v(g['fuzzy_todas']['x'])};"]
for nome, chave, n in (("TAB", "pid_tabela", 3), ("ZHAO_T", "fuzzy_tabela", 4)):
    x = g[chave]["x"]
    L.append(f"static const float {nome}[{n}][3] = {{" + ", ".join(v(x[3 * i:3 * i + 3]) for i in range(n)) + "};")
L += [mat("R_KP", _KP), mat("R_KD", _KD), mat("R_AL", _AL)]
(AQUI / "custo_uno" / "ganhos.h").write_text("\n".join(L) + "\n", encoding="utf-8")
