"""Verifica se os pedidos BR de invenção sem resumo são PCT, cruzando o PATSTAT com a BADEPI v12 (INPI).

Uso: py src/etapa3_pct.py <patstat.csv> <ptn_deposito.csv> <ptn_pct.csv> <saida.csv>
"""
import csv
import sys
from collections import Counter
from datetime import date

LIMITE = 180


def ler(caminho):
    with open(caminho, encoding="latin-1", newline="") as f:
        for r in csv.reader(f, delimiter=";"):
            if r and r[0].strip() != "NO_PEDIDO":
                yield r


def intervalos(linhas):
    d = {}
    for r in linhas:
        try:
            d[r[0].strip()] = (date.fromisoformat(r[2][:10]) - date.fromisoformat(r[3][:10])).days
        except (ValueError, IndexError):
            pass
    return d


def validar(dias, pct):
    return Counter((n in pct, v > LIMITE) for n, v in dias.items() if n[:2] in ("10", "11") and len(n) == 12)


def cruzar(linhas, dias):
    t, vistos = {}, set()
    for r in linhas:
        ano, i = r["appln_filing_date"][:4], r["appln_id"]
        if r["appln_auth"] != "BR" or r["ipr_type"] != "PI" or not "2006" <= ano <= "2010" or i in vistos:
            continue
        vistos.add(i)
        tem = bool(r["resumo"].strip()) and r["idioma_resumo"].strip().lower() == "pt"
        c = t.setdefault((ano, "com" if tem else "sem"), Counter())
        v = dias.get(r["appln_nr"].strip())
        c["total"] += 1
        c["com_datas"] += v is not None
        c["tardio"] += v is not None and v > LIMITE
    return t


def main():
    csv.field_size_limit(10**9)
    patstat, dep, pct, saida = sys.argv[1:5]
    dias, p = intervalos(ler(dep)), {r[0].strip() for r in ler(pct)}
    v = validar(dias, p)
    print(f"validação: PCT com entrada tardia {v[True, True] / (v[True, True] + v[True, False]):.1%};",
          f"não PCT com entrada tardia {v[False, True] / (v[False, True] + v[False, False]):.1%}", dict(v))
    with open(patstat, encoding="utf-8-sig", newline="") as f:
        t = cruzar(csv.DictReader(f), dias)
    for s in ("com", "sem"):
        t["2006-10", s] = sum((c for (a, x), c in list(t.items()) if x == s), Counter())
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ano", "resumo_pt", "pedidos", "com_datas_no_inpi", "entrada_tardia", "parcela_tardia"])
        for (a, s), c in sorted(t.items()):
            linha = [a, s, c["total"], c["com_datas"], c["tardio"], f"{c['tardio'] / max(c['com_datas'], 1):.4f}"]
            w.writerow(linha)
            print(*linha)


if __name__ == "__main__":
    main()
