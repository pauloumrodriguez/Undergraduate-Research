"""Restaura as maiusculas acentuadas que o portal novo do INPI apaga.

Uso: py src/etapa4_restaura_maiusculas.py prova                            (gabarito: resumos do pePI)
     py src/etapa4_restaura_maiusculas.py restaura                         (resumos_restaurados.csv e revisao_maiusculas.csv)
     py src/etapa4_restaura_maiusculas.py aplica                           (resumos_finais.csv, com as correcoes conferidas)
Os titulos vem de resultados/etapa4/titulos_inpi.csv (pedido, titulo, fonte).
So troca com par unico no titulo da propria patente; o resto fica com a marca e vai para a revisao.
A planilha original nao muda.
"""
import csv
import html
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acentos import _byte, corrige

PASTA = "resultados/etapa4/"
PLANILHA = PASTA + "resumos_manual_tema2.xlsx"
TITULOS = PASTA + "titulos_inpi.csv"
MARCA = "\x01"
PERDIDA = "□"
MAI = "A-ZÀ-ÖØ-Þ"
LETRA = "A-Za-zÀ-ÖØ-öø-ÿ"
SOLTO = re.compile("Ã(?![\x80-\xbf\u0152-\u2122])")
T_PORTAL = re.compile(r"Patente • (?:BR)?(\w+)\n(?:(?!Patente • ).)*?\(54\) Título\n(.*?)\n\(57\) Resumo", re.S)
T_PEPI = re.compile(r"SearchParameter=(\w+?)(?:%20)+(?:(?!SearchParameter=).)*?\(54\) Título:\n(.*?)\n+\(57\) Resumo", re.S)


def marca(bruto):
    """Texto com os acentos recuperados; cada letra perdida vira MARCA."""
    s = re.sub(rf"(?<=[a-zà-ÿ,;)\d] )Ã (?=s\b|quel[ea]s?\b)", "Ã\xa0", bruto.replace("\xa0", " "))
    s = re.sub(r"(?<=[a-z,;)\d\xa0-\xbf] )Ã {1,2}(?=[a-z]|Ã[\xa1-\xbf])", "Ã\xa0 ", s)
    return corrige(SOLTO.sub(MARCA, s))


def palavras(titulo):
    return set(re.findall(f"[{MAI}]+", titulo.upper()))


def pares(trecho, lexico):
    p = re.compile("".join("[À-ÖØ-Þ]" if c == MARCA else re.escape(c.upper()) for c in trecho))
    return sorted(w for w in lexico if p.fullmatch(w))


def formas(palavra):
    """A palavra inteira e, se vier colada na seguinte ("POÇOMétodo"), so a parte maiuscula ("POÇOA presente" perde o A)."""
    yield palavra
    m = re.match(f"([{MAI}{MARCA}]+)[{MAI}{MARCA}][a-zà-ÿ]", palavra)
    if m and MARCA in m[1]:
        yield m[1]
    if re.fullmatch(f"[{MAI}{MARCA}]+[AEO]", palavra) and MARCA in palavra[:-1]:
        yield palavra[:-1]


def restaura(bruto, titulo, outros=()):
    """(texto, [(palavra, sugestoes, contexto)]). Sobra PERDIDA no lugar do que nao foi resolvido."""
    texto, proprio, revisao = marca(bruto), palavras(titulo), []

    def troca(m):
        p = m[0]
        for f in formas(p):
            c = pares(f, proprio)
            if len(c) == 1 and f.strip(MARCA):
                novo = "".join(b if a == MARCA else a for a, b in zip(f, c[0])) + p[len(f):]
                if MARCA not in novo:
                    return novo
        sug = next((c for f in formas(p) if f.strip(MARCA) and (c := pares(f, proprio) or pares(f, outros))), [])
        revisao.append((p.replace(MARCA, PERDIDA), sug,
                        texto[max(0, m.start() - 40):m.end() + 40].replace(MARCA, PERDIDA)))
        return p

    novo = re.sub(f"[{LETRA}]*{MARCA}[{LETRA}{MARCA}]*", troca, texto)
    return novo.replace(MARCA, PERDIDA), revisao


def apaga(bruto):
    """Imita o portal: some o segundo byte das maiusculas acentuadas."""
    return re.sub("Ã([\x80-\x9f\u0152-\u2122])", lambda m: "Ã" if 0x80 <= _byte(m[1])[0] <= 0x9f else m[0], bruto)


def confere(original, obtido):
    """(certas, erradas, deixadas) comparando letra a letra com o original."""
    if len(original) != len(obtido):
        return 0, 1, 0
    dif = [(a, b) for a, b in zip(original, obtido) if a != b]
    deixadas = sum(b == PERDIDA for _, b in dif)
    return sum(a in "ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞ" for a in original) - len(dif), len(dif) - deixadas, deixadas


def valida(palavra, correcao):
    """A correcao so pode trocar cada PERDIDA por uma maiuscula acentuada."""
    return len(palavra) == len(correcao) and all(
        a == b or (a == PERDIDA and re.fullmatch("[À-ÖØ-Þ]", b)) for a, b in zip(palavra, correcao))


def aplica_correcoes(texto, correcoes):
    """Aplica, na ordem do texto, [(palavra, correcao)]; correcao vazia mantem a marca."""
    fila = iter(correcoes)

    def troca(m):
        palavra, correcao = next(fila, (None, None))
        if palavra != m[0]:
            raise ValueError(f"esperava {palavra}, achei {m[0]}")
        if correcao and not valida(palavra, correcao):
            raise ValueError(f"correcao invalida: {palavra} -> {correcao}")
        return correcao or palavra

    novo = re.sub(f"[{LETRA}]*{PERDIDA}[{LETRA}{PERDIDA}]*", troca, texto)
    if next(fila, None) is not None:
        raise ValueError("sobrou correcao sem lugar no texto")
    return novo


def le_planilha():
    with zipfile.ZipFile(PLANILHA) as z:
        for aba, k in (("consultar", 1), ("reserva", 2)):
            for l in re.findall(r"<row .*?</row>", z.read(f"xl/worksheets/sheet{k}.xml").decode(), re.S)[1:]:
                c = {a: html.unescape(t) for a, t in
                     re.findall(r'<c r="([A-Z])\d+"[^>]*><is><t[^>]*>(.*?)</t>', l, re.S)}
                if c.get("E"):
                    yield aba, int(re.search(r"<v>(\d+)</v>", l)[1]), c["B"], c["E"], "portal novo" in c.get("F", "")


def grava(nome, cabecalho, linhas):
    with open(nome, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([cabecalho, *linhas])


def le_titulos():
    with open(TITULOS, encoding="utf-8-sig", newline="") as f:
        return {r["pedido"]: r["titulo"] for r in csv.DictReader(f)}


def prova():
    tit, soma, casos, sem = le_titulos(), [0, 0, 0], 0, []
    for aba, n, p, bruto, portal in le_planilha():
        if portal or aba != "consultar":
            continue
        if p not in tit:
            sem.append(p)
        casos += 1
        certo = marca(bruto)
        obtido, _ = restaura(apaga(bruto), tit.get(p, ""))
        r = confere(certo, obtido)
        soma = [a + b for a, b in zip(soma, r)]
        if r[1]:
            i = next((i for i, (a, b) in enumerate(zip(certo, obtido)) if a != b and b != PERDIDA), 0)
            print("ERRO", n, p, repr(certo[max(0, i - 25):i + 25]), "->", repr(obtido[max(0, i - 25):i + 25]))
    print(casos, "resumos | certas", soma[0], "| ERRADAS", soma[1], "| para revisao", soma[2], "| sem titulo", sem)


def principal():
    tit = le_titulos()
    outros = set().union(*map(palavras, tit.values()))
    textos_, rev = [], []
    for aba, n, p, bruto, portal in le_planilha():
        if not portal:
            continue
        t, r = restaura(bruto, tit[p], outros)
        textos_.append((aba, n, p, len(r), t))
        rev += [(aba, n, p, w, " / ".join(s), "", ctx) for w, s, ctx in r]
    grava(PASTA + "resumos_restaurados.csv", ["aba", "n", "pedido", "pendentes", "resumo"], textos_)
    grava(PASTA + "revisao_maiusculas.csv",
          ["aba", "n", "pedido", "palavra", "sugestao", "correcao", "contexto"], rev)
    print(len(textos_), "resumos |", sum(not x[3] for x in textos_), "completos |", len(rev), "palavras para revisao,",
          sum(bool(x[4]) for x in rev), "com sugestao")


def aplica():
    def le(nome):
        with open(PASTA + nome, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    por = {}
    for r in le("correcoes_maiusculas.csv"):
        por.setdefault((r["aba"], r["n"], r["pedido"]), []).append((r["palavra"], r["correcao"].strip()))
    saida = []
    for r in le("resumos_restaurados.csv"):
        t = aplica_correcoes(r["resumo"], por.pop((r["aba"], r["n"], r["pedido"]), []))
        saida.append((r["aba"], r["n"], r["pedido"], t.count(PERDIDA), t))
    if por:
        raise ValueError(f"correcoes sem resumo: {list(por)}")
    grava(PASTA + "resumos_finais.csv", ["aba", "n", "pedido", "pendentes", "resumo"], saida)
    print(len(saida), "resumos |", sum(x[3] for x in saida), "letras ainda pendentes")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"prova": prova, "restaura": principal, "aplica": aplica}[sys.argv[1]](*sys.argv[2:])
