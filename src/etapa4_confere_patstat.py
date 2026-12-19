"""Confere o tema no PATSTAT e mede a rede 2010-14; depósitos depois de 2015 são descartados sem contar.

Uso: py src/etapa4_confere_patstat.py <patstat.csv> <consulta_A.csv> <listas_ipc_proposta.csv> <tema> <saida.csv>
"""
import csv
import sys

from etapa4_gerar_sql import codigos_do_tema

JANELAS = {"A treino 2006-10": ("2006", "2010"), "A teste 2011-15": ("2011", "2015"), "B treino 2010-14": ("2010", "2014")}


def do_patstat(linhas, lista):
    ano, tema = {}, set()
    for r in linhas:
        a = r["appln_filing_date"][:4]
        if not "2005" <= a <= "2015" or r["appln_auth"] != "BR" or r["ipr_type"] != "PI":
            continue
        k = r["docdb_family_id"]
        ano[k] = min(ano.get(k, "9999"), a)
        if {c.replace(" ", "") for c in r["ipc_class_symbol"].split(";")} & lista:
            tema.add(k)
    return {k: ano[k] for k in tema}


def do_google(linhas):
    ano, com = {}, set()
    for r in linhas:
        k, a = r["familia"], r["deposito"][:4]
        if a > "2015":
            raise ValueError("depósito depois de 2015")
        ano[k] = min(ano.get(k, "9999"), a)
        if r["resumo_pt"] == "true":
            com.add(k)
    return ano, com


def comparar(google, com, patstat):
    return [{"rede": n, "google_familias": sum(a <= v <= b for v in google.values()),
             "google_com_resumo": sum(a <= google[k] <= b for k in com),
             "patstat_familias": sum(a <= v <= b for v in patstat.values())} for n, (a, b) in JANELAS.items()]


def main(arq_patstat, consulta, listas, tema, saida):
    csv.field_size_limit(10**9)
    with open(listas, encoding="utf-8-sig", newline="") as f:
        lista = set(codigos_do_tema(csv.DictReader(f), tema))
    with open(consulta, encoding="utf-8-sig", newline="") as f:
        google, com = do_google(csv.DictReader(f))
    with open(arq_patstat, encoding="utf-8-sig", newline="") as f:
        patstat = do_patstat(csv.DictReader(f), lista)
    linhas = comparar(google, com, patstat)
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    for x in linhas:
        print(x)
    print("em comum", len(google.keys() & patstat.keys()), "| só no Google", sorted(google.keys() - patstat.keys())[:5],
          "| só no PATSTAT", sorted(patstat.keys() - google.keys())[:5])


if __name__ == "__main__":
    main(*sys.argv[1:])
