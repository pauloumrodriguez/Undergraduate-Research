"""Mede, na base inteira, quanto do IPC dos pedidos BR de invenção é posterior ao corte de cada rede.

Uso: py src/etapa4_reclassificacao.py <patstat.csv> <EN_ipc_scheme_20260101.xml> <saida.csv>
"""
import csv
import re
import sys

from etapa4_listas_ipc import formatar

REDES = {"A treino 2006-10": ("2006", "2010"), "A teste 2011-15": ("2011", "2015"),
         "B treino 2010-14": ("2010", "2014"), "B teste 2013-17": ("2013", "2017")}


def datas_de_criacao(xml):
    padrao = r'<ipcEntry kind="[m1-9AB]" symbol="([^"]{14})"(?: edition="([^"]+)")?'
    return {formatar(s).replace(" ", ""): min(e.split(",")) for s, e in re.findall(padrao, xml) if e}


def medir(linhas, criado, redes=REDES):
    campos = ("pedidos", "pedidos_com_posterior", "codigos", "posteriores", "posteriores_com_grupo_no_corte",
              "fora_da_edicao_2026")
    total = {r: dict.fromkeys(campos, 0) for r in redes}
    for x in linhas:
        if x["appln_auth"] != "BR" or x["ipr_type"] != "PI":
            continue
        cods = {c.replace(" ", "") for c in x["ipc_class_symbol"].split(";") if "/" in c}
        for rede, (ini, fim) in redes.items():
            if not cods or not ini <= x["appln_filing_date"][:4] <= fim:
                continue
            corte, t = fim + "1231", total[rede]
            post = {c for c in cods if criado.get(c, "") > corte}
            t["pedidos"] += 1
            t["pedidos_com_posterior"] += bool(post)
            t["codigos"] += len(cods)
            t["posteriores"] += len(post)
            t["posteriores_com_grupo_no_corte"] += sum(
                criado.get(c.split("/")[0] + "/00", "9") <= corte for c in post)
            t["fora_da_edicao_2026"] += sum(c not in criado for c in cods)
    return total


def main():
    csv.field_size_limit(10**9)
    patstat, xml, saida = sys.argv[1:4]
    criado = datas_de_criacao(open(xml, encoding="utf-8").read())
    with open(patstat, encoding="utf-8-sig", newline="") as f:
        total = medir(csv.DictReader(f), criado)
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rede", *next(iter(total.values()))])
        for rede, t in total.items():
            w.writerow([rede, *t.values()])
            print(rede, f"pedidos {t['pedidos_com_posterior'] / t['pedidos']:.1%}",
                  f"codigos {t['posteriores'] / t['codigos']:.1%}",
                  f"com grupo no corte {t['posteriores_com_grupo_no_corte'] / t['posteriores']:.0%}")


if __name__ == "__main__":
    main()
