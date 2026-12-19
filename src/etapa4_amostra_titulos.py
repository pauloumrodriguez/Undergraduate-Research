"""Sorteia 30 títulos por lista de IPC para julgar o ruído, sem informar contagem por tema.

Uso: py src/etapa4_amostra_titulos.py <patstat.csv> <listas_ipc.csv> <saida.csv>
"""
import csv
import hashlib
import sys

SEMENTE = "20261216"


def codigos(texto):
    return {c.replace(" ", "") for c in texto.split(";") if c.strip()}


def na_lista(ipcs, abertos, subclasses):
    return {c for c in ipcs if c in abertos or c[:4] in subclasses}


def sortear(linhas, listas, n=30):
    pot = {k: {} for k in listas}
    for r in linhas:
        if r["appln_auth"] != "BR" or r["ipr_type"] != "PI" or not "2006" <= r["appln_filing_date"][:4] <= "2010":
            continue
        ipcs = codigos(r["ipc_class_symbol"])
        for k, (abertos, subs) in listas.items():
            achou = na_lista(ipcs, abertos, subs)
            if achou:
                h = hashlib.sha256(f"{SEMENTE}{k}{r['appln_id']}".encode()).hexdigest()
                pot[k][h] = (r, achou)
                if len(pot[k]) > 20 * n:
                    pot[k] = dict(sorted(pot[k].items())[:n])
    return {k: [x for _, x in sorted(v.items())[:n]] for k, v in pot.items()}


def main():
    csv.field_size_limit(10**9)
    patstat, arq_listas, saida = sys.argv[1:4]
    listas = {}
    for x in csv.DictReader(open(arq_listas, encoding="utf-8-sig")):
        ab, subs = listas.setdefault((x["tema"], x["versao"]), (set(), set()))
        ab.add(x["codigo"])
        if "/" not in x["raiz"]:
            subs.add(x["raiz"])
    with open(patstat, encoding="utf-8-sig", newline="") as f:
        s = sortear(csv.DictReader(f), listas)
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tema", "versao", "n", "appln_id", "titulo", "ipcs_da_lista", "todos_ipcs"])
        for (t, v), itens in s.items():
            for i, (r, a) in enumerate(itens, 1):
                w.writerow([t, v, i, r["appln_id"], r["titulo"], "; ".join(sorted(a)), r["ipc_class_symbol"]])


if __name__ == "__main__":
    main()
