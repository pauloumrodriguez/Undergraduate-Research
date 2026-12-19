"""Sorteia, de forma reprodutível, pedidos BR de invenção (2006-2010) com e sem resumo em português.

Uso: py src/etapa3_sorteio.py <patstat_brasil_geral.csv> <saida.csv> <n_sem> <n_com> <semente> [csv_a_excluir]
"""
import csv
import random
import sys


def sortear(linhas, n_sem, n_com, semente, excluir=()):
    excluir, vistos = set(excluir), set()
    grupos = {"sem": [], "com": []}
    for r in linhas:
        i = r["appln_id"]
        if (r["appln_auth"] != "BR" or r["ipr_type"] != "PI" or i in vistos or i in excluir
                or not "2006" <= r["appln_filing_date"][:4] <= "2010"):
            continue
        vistos.add(i)
        tem = bool(r["resumo"].strip()) and r["idioma_resumo"].strip().lower() == "pt"
        grupos["com" if tem else "sem"].append(
            {"appln_id": i, "pedido": r["appln_nr"], "publicacao": r["numero_publicacao"],
             "deposito": r["appln_filing_date"][:10], "resumo_no_patstat": "sim" if tem else "não",
             "titulo": r["titulo"]})
    rng, saida = random.Random(semente), []
    for nome, n in (("sem", n_sem), ("com", n_com)):
        saida += rng.sample(sorted(grupos[nome], key=lambda x: int(x["appln_id"])), n)
    return saida


def main(origem, destino, n_sem, n_com, semente, excluir=None):
    csv.field_size_limit(10**9)
    fora = []
    if excluir:
        with open(excluir, encoding="utf-8", newline="") as f:
            fora = [r["appln_id"] for r in csv.DictReader(f)]
    with open(origem, encoding="utf-8-sig", newline="") as f:
        s = sortear(csv.DictReader(f), int(n_sem), int(n_com), int(semente), fora)
    with open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(s[0]))
        w.writeheader()
        w.writerows(s)
    for r in s:
        print(" | ".join(r[k][:80] for k in ("pedido", "publicacao", "deposito", "resumo_no_patstat", "titulo")))


if __name__ == "__main__":
    main(*sys.argv[1:])
