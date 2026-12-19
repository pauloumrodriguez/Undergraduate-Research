"""Compara os resumos do INPI e do PATSTAT nos 20 pedidos sorteados, para saber se são o mesmo texto.

Uso: py src/etapa3_mesmo_texto.py <patstat.csv> <triagem_preencher.csv> <sorteio_triagem.csv> <saida.csv>
"""
import csv
import difflib
import re
import sys
import unicodedata

LIMIAR, MINIMO, PARES = 0.90, 18, 20


def normalizar(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def semelhanca(a, b):
    a, b = normalizar(a), normalizar(b)
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0


def passa(valores):
    if len(valores) != PARES:
        raise ValueError(f"esperava {PARES} pares, veio {len(valores)}")
    return sum(v >= LIMIAR for v in valores) >= MINIMO


def main(patstat, triagem, sorteio, saida):
    csv.field_size_limit(10**9)
    with open(triagem, encoding="utf-8-sig", newline="") as f:
        inpi = {r["pedido"]: r["resumo_acentos_corrigidos"] for r in csv.DictReader(f, delimiter=";")
                if r["grupo"].startswith("COM")}
    with open(sorteio, encoding="utf-8-sig", newline="") as f:
        ids = {r["appln_id"]: r["pedido"] for r in csv.DictReader(f) if r["pedido"] in inpi}
    textos = {p: set() for p in inpi}
    with open(patstat, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["appln_id"] in ids and r["resumo"].strip() and r["idioma_resumo"].strip().lower() == "pt":
                textos[ids[r["appln_id"]]].add(r["resumo"])
    linhas = []
    for p, t in inpi.items():
        if len(t and textos[p]) != 1:
            raise ValueError(f"{p}: {len(textos[p])} resumos no PATSTAT")
        pat = next(iter(textos[p]))
        linhas.append({"pedido": p, "semelhanca": round(semelhanca(t, pat), 4), "resumo_inpi": t, "resumo_patstat": pat})
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    v = [semelhanca(l["resumo_inpi"], l["resumo_patstat"]) for l in linhas]
    for l in linhas:
        print(l["pedido"], l["semelhanca"], len(l["resumo_inpi"]), len(l["resumo_patstat"]))
    print(sum(x >= LIMIAR for x in v), "de", len(v), "->", "PASSA" if passa(v) else "NAO PASSA")


if __name__ == "__main__":
    main(*sys.argv[1:])
