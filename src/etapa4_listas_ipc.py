"""Abre as listas de IPC dos temas candidatos no esquema oficial da OMPI.
C11C 3/10, C02F 3/28 e C10L 9/08 ficaram fora pelo ruído visto nos títulos, antes de qualquer contagem.

Uso: py src/etapa4_listas_ipc.py <pasta_dos_xml> <saida.csv>
"""
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OFFSHORE = [
    "E21B 7/12", "E21B 15/02", "E21B 17/01", "E21B 19/09", "E21B 25/18", "E21B 29/12", "E21B 33/035",
    "E21B 33/043", "E21B 33/064", "E21B 33/076", "E21B 34/04", "E21B 41/04", "E21B 41/06", "E21B 41/08",
    "E21B 41/10", "E21B 43/01", "E21B 43/36", "E02B 17/00", "B63B 21/50", "B63B 22/02", "B63B 35/03",
    "B63B 35/44", "F16L 1/12", "F16L 1/26", "G01V 1/38",
]
BIO_LIQUIDOS = ["C10L 1/02", "C10G 3/00", "C12P 7/06", "C13K 1/02"]
BIOFARMACOS = ["A61K 38/00", "A61K 39/00", "A61K 48/00", "C07K 14/00", "C07K 16/00", "C07K 19/00"]
LISTAS = {
    ("1_offshore", "principal"): OFFSHORE,
    ("2_petroleo_ep", "principal"): ["E21B", "C09K 8/00", "G01V 1/40", "G01V 3/18", "G01V 5/04"]
    + [c for c in OFFSHORE if not c.startswith("E21B")],
    ("3_bioenergia", "principal"): BIO_LIQUIDOS + ["C10L 5/40", "C10B 53/02", "C12P 5/02", "C12M 1/107", "C02F 11/04"],
    ("3_bioenergia", "recorte"): BIO_LIQUIDOS,
    ("4_saude_biotec", "principal"): ["C07G", "C07K", "C12M", "C12N", "C12P", "C12Q", "C12R", "C12S", "A61P"]
    + [f"A61K {g}/00" for g in (6, 9, 31, 33, 35, 36, 38, 39, 41, 45, 47, 48, 49, 50, 51,
                                101, 103, 125, 127, 129, 131, 133, 135)],
    ("4_saude_biotec", "recorte"): BIOFARMACOS,
}


def formatar(simbolo):
    if len(simbolo) != 14:
        return simbolo
    sub = simbolo[8:].rstrip("0").ljust(2, "0")
    return f"{simbolo[:4]} {int(simbolo[4:8])}/{sub}"


def ler_esquema(caminho):
    nos = {}

    def local(e):
        return e.tag.rsplit("}", 1)[-1]

    def titulo(e):
        partes = []
        for tb in e:
            if local(tb) == "textBody":
                for t in tb:
                    if local(t) == "title":
                        for p in t:
                            partes += ["".join(x.itertext()) for x in p if local(x) == "text"]
        return re.sub(r"\s+", " ", "; ".join(partes)).strip()

    def descer(e, pai):
        for f in e:
            if local(f) == "fr":
                continue
            if local(f) != "ipcEntry":
                if local(f) not in ("textBody",):
                    descer(f, pai)
                continue
            if f.get("lang") == "FR":
                continue
            if f.get("kind") in set("scum123456789AB"):
                cod = formatar(f.get("symbol"))
                no = nos.setdefault(cod, {"titulo": titulo(f), "filhos": set()})
                if pai and pai != cod:
                    nos[pai]["filhos"].add(cod)
                descer(f, cod)
                no["titulo"] = no["titulo"] or titulo(f)
            else:
                descer(f, pai)

    descer(ET.parse(caminho).getroot(), None)
    return nos


def abrir(codigo, esquema):
    if codigo not in esquema:
        return set()
    achados, fila = set(), [codigo]
    while fila:
        c = fila.pop()
        if c not in achados:
            achados.add(c)
            fila += esquema[c]["filhos"]
    return achados


def montar(listas, esquemas):
    linhas, ausentes = [], []
    for (tema, versao), raizes in listas.items():
        vistos = set()
        for raiz in raizes:
            for ed, esq in esquemas.items():
                if raiz not in esq:
                    ausentes.append((tema, versao, raiz, ed))
                for c in abrir(raiz, esq) - vistos:
                    if "/" in c:
                        linhas.append({"tema": tema, "versao": versao, "raiz": raiz,
                                       "codigo": c.replace(" ", ""), "titulo_oficial": esq[c]["titulo"]})
                    vistos.add(c)
    linhas.sort(key=lambda x: (x["tema"], x["versao"], x["codigo"]))
    return linhas, ausentes


def main():
    pasta, saida = Path(sys.argv[1]), Path(sys.argv[2])
    arquivos = {"2026.01": "EN_ipc_scheme_20260101.xml", "2016.01": "EN_ipc_scheme_20160101.xml",
                "2006.01": "ipcr_scheme_20060101.xml"}
    esquemas = {ed: ler_esquema(next(pasta.rglob(nome))) for ed, nome in arquivos.items()}
    linhas, ausentes = montar(LISTAS, esquemas)
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    for chave, raizes in LISTAS.items():
        n = sum((x["tema"], x["versao"]) == chave for x in linhas)
        print(*chave, f"{len(raizes)} raízes", f"{n} códigos abertos")
    for tema in {t for t, _ in LISTAS}:
        cod = {v: {x["codigo"] for x in linhas if (x["tema"], x["versao"]) == (tema, v)}
               for v in ("principal", "recorte")}
        if cod["recorte"]:
            print(tema, "recorte contido na principal:", cod["recorte"] <= cod["principal"])
    print("ausentes:", ausentes or "nenhum")


if __name__ == "__main__":
    main()
