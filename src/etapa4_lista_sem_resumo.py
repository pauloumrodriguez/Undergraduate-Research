"""Lista os pedidos das famílias de 2006-10 sem resumo em português, para pedir os textos ao INPI.

Uso: py src/etapa4_lista_sem_resumo.py <consulta_A.csv> <saida.csv>
"""
import csv
import sys


def sem_resumo(linhas, ini="2006", fim="2010"):
    ano, com, linhas = {}, set(), list(linhas)
    for r in linhas:
        ano[r["familia"]] = min(ano.get(r["familia"], "9999"), r["deposito"][:4])
        if r["resumo_pt"] == "true":
            com.add(r["familia"])
    return [r for r in linhas if r["familia"] not in com and ini <= ano[r["familia"]] <= fim]


def main(entrada, saida):
    with open(entrada, encoding="utf-8-sig", newline="") as f:
        x = sem_resumo(csv.DictReader(f))
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pedido", "deposito", "familia"])
        w.writerows([r["pedido"], r["deposito"], r["familia"]] for r in x)
    print(len(x), "pedidos,", len({r["familia"] for r in x}), "famílias; ex.:", [r["pedido"] for r in x[:3] + x[-3:]])


if __name__ == "__main__":
    main(*sys.argv[1:])
