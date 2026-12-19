"""Mede a cobertura de resumo em português na extração PATSTAT que eu já tinha, sem separar por tema.

Uso: py src/etapa3_patstat.py <patstat_brasil_geral.csv> <saida.csv>
"""
import csv
import sys
from collections import defaultdict


def grupo_depositante(paises):
    lista = [p.strip() for p in paises.split(";") if p.strip()]
    if not lista:
        return "sem país"
    return "algum BR" if "BR" in lista else "só estrangeiro"


def contar(linhas, ano_min=2005, ano_max=2020):
    vistos, contas = set(), defaultdict(lambda: [0, 0])
    for r in linhas:
        if r["appln_auth"] != "BR" or r["ipr_type"] != "PI" or r["appln_id"] in vistos:
            continue
        vistos.add(r["appln_id"])
        ano = r["appln_filing_date"][:4]
        if not ano.isdigit() or not ano_min <= int(ano) <= ano_max:
            continue
        tem = bool(r["resumo"].strip()) and r["idioma_resumo"].strip().lower() == "pt"
        for g in ("todos", grupo_depositante(r["pais_depositante"])):
            contas[(int(ano), g)][0] += 1
            contas[(int(ano), g)][1] += tem
    return dict(contas)


def janela(contas, ini, fim, grupo="todos"):
    n = sum(v[0] for (a, g), v in contas.items() if ini <= a <= fim and g == grupo)
    c = sum(v[1] for (a, g), v in contas.items() if ini <= a <= fim and g == grupo)
    return n, c, (100 * c / n if n else None)


def main(origem, saida):
    csv.field_size_limit(10**9)
    with open(origem, encoding="utf-8-sig", newline="") as f:
        contas = contar(csv.DictReader(f))
    with open(saida, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ano_deposito", "depositante", "n_pedidos", "n_com_resumo_pt", "pct_com_resumo_pt"])
        for (a, g), (n, c) in sorted(contas.items()):
            w.writerow([a, g, n, c, f"{100 * c / n:.1f}"])
    for ini, fim in ((2006, 2010), (2011, 2015), (2010, 2014), (2013, 2017), (2008, 2010)):
        for g in ("todos", "algum BR", "só estrangeiro"):
            n, c, p = janela(contas, ini, fim, g)
            print(f"{ini}-{fim} {g}: {n} pedidos, {p:.1f}%")


if __name__ == "__main__":
    main(*sys.argv[1:3])
