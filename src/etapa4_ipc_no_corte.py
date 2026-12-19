"""Expressa cada código IPC na edição vigente no corte da rede, para não usar classificação posterior.

Uso: py src/etapa4_ipc_no_corte.py <patstat.csv> <pasta_esquemas> <pasta_concordancias> <saida.csv>
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from etapa4_listas_ipc import formatar, ler_esquema
from etapa4_reclassificacao import REDES, datas_de_criacao

EDICAO = {"2010": "20100101", "2014": "20140101", "2015": "20150101", "2017": "20170101"}
CAMPOS = ("pedidos", "codigos", "extinto_antes_do_corte", "posteriores", "origem_unica", "varias_uma_no_pedido",
          "varias_nivel_comum_subgrupo", "varias_grupo_principal", "nivel_acima", "varias_grupos_diferentes",
          "sem_origem", "acima_existia", "acima_fora_das_origens")


def ler_concordancia(xml):
    origens = defaultdict(set)
    for de, corpo in re.findall(r'<concordance from-symbol="([^"]+)"[^>]*>(.*?)</concordance>', xml, re.S):
        for alvo in re.findall(r"<concordance-to [^>]*>", corpo):
            para = re.search(r'to-symbol="([^"]+)"', alvo)
            if para and 'modification="n"' in alvo and para[1] != de:
                origens[formatar(para[1]).replace(" ", "")].add(formatar(de).replace(" ", ""))
    return dict(origens)


class Corte:
    def __init__(self, pai_corte, pai_hoje, criado, conc, edicao):
        self.pai, self.pai_hoje, self.conc, self.edicao = pai_corte, pai_hoje, conc, edicao
        self.criado = dict(criado)
        for ed, novos in conc.items():
            for c in novos:
                self.criado.setdefault(c, ed)
        self.memo = {}

    def cadeia(self, c):
        saida = []
        while c and "/" in c:
            saida.append(c)
            c = self.pai.get(c)
        return saida

    def nivel_acima(self, c):
        c = self.pai_hoje.get(c)
        while c and "/" in c:
            if c in self.pai:
                return c
            c = self.pai_hoje.get(c)
        return None

    def origens(self, c):
        if c in self.pai:
            return frozenset([c])
        if c not in self.memo:
            self.memo[c] = frozenset()
            achados = set()
            for o in self.conc.get(self.criado.get(c), {}).get(c, ()):
                if "/" in o:
                    achados |= self.origens(o)
            self.memo[c] = frozenset(achados)
        return self.memo[c]

    def traduzir(self, c, pedido):
        if c in self.pai:
            return "igual", c
        if self.criado.get(c, "0") <= self.edicao:
            return "extinto_antes_do_corte", c
        alvos = self.origens(c)
        if len(alvos) == 1:
            return "origem_unica", next(iter(alvos))
        if alvos & pedido:
            return "varias_uma_no_pedido", None
        if alvos:
            cadeias = [self.cadeia(a) for a in alvos]
            comum = [x for x in cadeias[0] if all(x in k for k in cadeias)]
            if not comum:
                return "varias_grupos_diferentes", None
            return ("varias_grupo_principal" if comum[0].endswith("/00") else "varias_nivel_comum_subgrupo"), comum[0]
        acima = self.nivel_acima(c)
        return ("nivel_acima", acima) if acima else ("sem_origem", None)


def medir(linhas, cortes, redes=REDES):
    t = {r: dict.fromkeys(CAMPOS, 0) for r in redes}
    for x in linhas:
        if x["appln_auth"] != "BR" or x["ipr_type"] != "PI":
            continue
        cods = {c.replace(" ", "") for c in x["ipc_class_symbol"].split(";") if "/" in c}
        for rede, (ini, fim) in redes.items():
            if not cods or not ini <= x["appln_filing_date"][:4] <= fim:
                continue
            k, v = cortes[fim], t[rede]
            v["pedidos"] += 1
            v["codigos"] += len(cods)
            for c in cods:
                classe, _ = k.traduzir(c, cods)
                if classe == "igual":
                    continue
                v[classe] += 1
                if classe != "extinto_antes_do_corte":
                    v["posteriores"] += 1
                    acima, alvos = k.nivel_acima(c), k.origens(c)
                    if acima and alvos:
                        v["acima_existia"] += 1
                        v["acima_fora_das_origens"] += not any(acima in k.cadeia(a) for a in alvos)
    return t


def pais(esquema):
    d = {c.replace(" ", ""): None for c in esquema if "/" in c}
    for p, no in esquema.items():
        for f in no["filhos"]:
            if "/" in f:
                d[f.replace(" ", "")] = p.replace(" ", "")
    return d


def main():
    csv.field_size_limit(10**9)
    patstat, esquemas, pasta, saida = sys.argv[1:5]
    atual = Path(esquemas) / "EN_ipc_scheme_20260101.xml"
    criado = datas_de_criacao(atual.read_text(encoding="utf-8"))
    hoje = pais(ler_esquema(atual))
    conc = {a.stem[-8:]: ler_concordancia(a.read_text(encoding="utf-8"))
            for a in sorted(Path(pasta).rglob("ipc_concordancelist_20*.xml"))}
    cortes = {ano: Corte(pais(ler_esquema(Path(esquemas) / f"EN_ipc_scheme_{ed}.xml")), hoje, criado, conc, ed)
              for ano, ed in EDICAO.items()}
    print({ano: len(k.pai) for ano, k in cortes.items()}, "códigos em cada edição")
    with open(patstat, encoding="utf-8-sig", newline="") as f:
        t = medir(csv.DictReader(f), cortes)
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rede", *CAMPOS])
        for rede, v in t.items():
            w.writerow([rede, *v.values()])
            p = v["posteriores"]
            print(rede, f"posteriores {p / v['codigos']:.1%}; extintos antes {v['extinto_antes_do_corte'] / v['codigos']:.2%};",
                  {c: f"{v[c] / p:.1%}" for c in CAMPOS[4:11]},
                  f"| nível acima fora das origens: {v['acima_fora_das_origens'] / v['acima_existia']:.1%} de {v['acima_existia'] / p:.1%}")


if __name__ == "__main__":
    main()
