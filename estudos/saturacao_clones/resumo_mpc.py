"""Soma os CSVs do teste com MPC nas tabelas da nota: python resumo_mpc.py"""
import csv, statistics as st

def tabela(arquivos, colunas):
    L = [r for a in arquivos for r in csv.DictReader(open(f"resultados/{a}.csv"))]
    print("\n" + ", ".join(arquivos)); print(f"{'variante':12s}" + "".join(f"{c:>12s}" for c in colunas) + "   redes  dist. máx. nominal  sobressinal do MPC")
    for v in dict.fromkeys(r["variante"] for r in L):
        S = {c: [r for r in L if r["variante"] == v and r["cenario"] == c] for c in colunas}; n = S["nominal"]
        print(f"{v:12s}" + "".join(f"{sum(int(r['saltos']) for r in S[c]):12d}" for c in colunas)
              + f"{sum(int(r['n']) for r in n):8d}{max(float(r['dist_max']) for r in n):18.2f} %{st.median(float(r['os_prof']) for r in n):18.2f} %")

tabela(["mpc_0_10", "mpc_10_20"], ["nominal", "ref_1.1", "ref_1.2", "carga", "ruido_0.1"])
tabela(["rampa"], ["nominal", "ref_1.1", "ref_1.2", "carga"])
