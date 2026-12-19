"""Monta a planilha da consulta manual dos resumos no INPI, com uma linha por família em ordem sorteada.

Uso: py src/etapa4_planilha_manual.py <sem_resumo.csv> <patstat.csv> <saida.xlsx>
"""
import csv
import random
import re
import sys
import zipfile
from xml.sax.saxutils import escape

SEMENTE = 20261218


def numero_inpi(pedido):
    m = re.fullmatch(r"BR-(PI\d{7}|\d{12})-A", pedido)
    if not m:
        raise ValueError(pedido)
    return m[1]


def ordenar(linhas, semente=SEMENTE):
    fam = {}
    for r in sorted(linhas, key=lambda r: (r["familia"], r["deposito"], r["pedido"])):
        fam.setdefault(r["familia"], []).append(r)
    ordem = sorted(fam)
    random.Random(semente).shuffle(ordem)
    return [fam[f][0] for f in ordem], [(i, r) for i, f in enumerate(ordem, 1) for r in fam[f][1:]]


def titulos(patstat, numeros):
    achados = {}
    for r in patstat:
        m = re.search(r"(PI\d{7}|\d{12})", r["numero_publicacao"] or "")
        if m and r["appln_auth"] == "BR" and m[1] in numeros and r["titulo"].strip():
            achados.setdefault(m[1], r["titulo"].strip())
    return achados


CAB = ["n", "pedido", "titulo", "tem_resumo", "resumo_colado", "observacao"]


def aba_xml(linhas):
    def cel(col, lin, v, estilo):
        if v == "":
            return f'<c r="{col}{lin}" s="{estilo}"/>'
        if isinstance(v, int):
            return f'<c r="{col}{lin}"><v>{v}</v></c>'
        return f'<c r="{col}{lin}" s="{estilo}" t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>'
    larg = "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate((6, 16, 60, 12, 70, 25), 1))
    corpo = "".join(f'<row r="{n}">' + "".join(cel(c, n, v, 1 if n == 1 else 2) for c, v in zip("ABCDEF", x)) + "</row>"
                    for n, x in enumerate([CAB] + linhas, 1))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0">'
            '<pane xSplit="2" ySplit="1" topLeftCell="C2" activePane="bottomRight" state="frozen"/></sheetView></sheetViews>'
            f'<cols>{larg}</cols><sheetData>{corpo}</sheetData><dataValidations count="1"><dataValidation type="list" allowBlank="1" '
            f'showErrorMessage="1" sqref="D2:D{max(2, len(linhas) + 1)}"><formula1>"sim,nao"</formula1></dataValidation></dataValidations></worksheet>')


def gravar_xlsx(saida, abas):
    ns = 'xmlns="http://schemas.openxmlformats.org/'
    cabeca = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    tipo = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    app = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    k = range(1, len(abas) + 1)
    with zipfile.ZipFile(saida, "x", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{cabeca}<Types {ns}package/2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{app}.sheet.main+xml"/>'
                   f'<Override PartName="/xl/styles.xml" ContentType="{app}.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{app}.worksheet+xml"/>' for i in k) + "</Types>")
        z.writestr("_rels/.rels", f'{cabeca}<Relationships {ns}package/2006/relationships"><Relationship Id="rId1" '
                   f'Type="{tipo}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'{cabeca}<workbook {ns}spreadsheetml/2006/main" xmlns:r="{tipo}"><sheets>'
                   + "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(abas, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", f'{cabeca}<Relationships {ns}package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i}" Type="{tipo}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in k)
                   + f'<Relationship Id="rId{len(abas) + 1}" Type="{tipo}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", f'{cabeca}<styleSheet {ns}spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
                   '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill>'
                   '<fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders>'
                   '<cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="3"><xf xfId="0"/><xf fontId="1" applyFont="1" xfId="0"/>'
                   '<xf numFmtId="49" applyNumberFormat="1" xfId="0"/></cellXfs></styleSheet>')
        for i, (_, linhas) in enumerate(abas, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", aba_xml(linhas))


def main(entrada, patstat, saida):
    csv.field_size_limit(10**9)
    with open(entrada, encoding="utf-8-sig", newline="") as f:
        principais, reserva = ordenar(csv.DictReader(f))
    with open(patstat, encoding="utf-8-sig", newline="") as f:
        tit = titulos(csv.DictReader(f), {numero_inpi(r["pedido"]) for r in principais + [x for _, x in reserva]})

    def linha(i, r):
        n = numero_inpi(r["pedido"])
        return [i, n, tit.get(n, ""), "", "", ""]
    a, b = [linha(i, r) for i, r in enumerate(principais, 1)], [linha(i, r) for i, r in reserva]
    gravar_xlsx(saida, [("consultar", a), ("reserva", b)])
    print(len(a), "famílias;", len(b), "na reserva; sem título:", sum(not x[2] for x in a))
    print([x[1:3] for x in a[:5]])


if __name__ == "__main__":
    main(*sys.argv[1:])
