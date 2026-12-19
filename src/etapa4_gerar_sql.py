"""Gera a consulta que extrai as famílias de um tema; o alvo do teste não é lido.

Uso: py src/etapa4_gerar_sql.py <listas_ipc_proposta.csv> <tema> <A|B> <numero> <pasta_sql>
"""
import csv
import sys
from pathlib import Path

FIM = {"A": 2015, "B": 2017}
MODELO = """-- Extrai as famílias do tema {tema} (plano {plano}), depósitos de 2005 a {fim}; o alvo do teste não é lido.
-- Gerada por src/etapa4_gerar_sql.py.
WITH pub AS (
  SELECT
    IF(family_id IS NULL OR family_id IN ('', '0', '-1'), CONCAT('sem_familia_', application_number), family_id) AS familia,
    application_number,
    filing_date,
    EXISTS(SELECT 1 FROM UNNEST(abstract_localized) AS a WHERE a.language = 'pt' AND LENGTH(a.text) > 0) AS resumo_pt,
    EXISTS(SELECT 1 FROM UNNEST(assignee_harmonized) AS h WHERE h.country_code = 'BR') AS depositante_br,
    ARRAY(SELECT DISTINCT REPLACE(i.code, ' ', '') FROM UNNEST(ipc) AS i WHERE i.code IS NOT NULL) AS codigos
  FROM ic_br.br_publicacoes
  WHERE application_kind = 'A'
    AND filing_date BETWEEN 20050101 AND {fim}1231
),
familias_do_tema AS (
  SELECT DISTINCT p.familia
  FROM pub AS p, UNNEST(p.codigos) AS c
  WHERE c IN (
    {codigos}
  )
)
SELECT
  p.familia,
  p.application_number AS pedido,
  MIN(p.filing_date) AS deposito,
  LOGICAL_OR(p.resumo_pt) AS resumo_pt,
  LOGICAL_OR(p.depositante_br) AS depositante_br,
  STRING_AGG(DISTINCT c, ';' ORDER BY c) AS ipc
FROM pub AS p
LEFT JOIN UNNEST(p.codigos) AS c
WHERE p.familia IN (SELECT t.familia FROM familias_do_tema AS t)
GROUP BY p.familia, p.application_number
ORDER BY p.familia, p.application_number;
"""


def codigos_do_tema(linhas, tema, versao="principal"):
    cods = sorted({r["codigo"] for r in linhas if r["tema"] == tema and r["versao"] == versao})
    if not cods:
        raise ValueError(f"tema sem códigos: {tema}")
    return cods


def gerar(cods, tema, plano, numero):
    partes = [", ".join(f"'{c}'" for c in cods[i:i + 6]) for i in range(0, len(cods), 6)]
    return MODELO.format(numero=numero, tema=tema, plano=plano, n=len(cods), fim=FIM[plano], codigos=",\n    ".join(partes))


def main(listas, tema, plano, numero, pasta):
    with open(listas, encoding="utf-8-sig", newline="") as f:
        cods = codigos_do_tema(csv.DictReader(f), tema)
    alvo = Path(pasta) / f"{numero}_{tema}_{plano}.sql"
    alvo.write_text(gerar(cods, tema, plano, numero), encoding="utf-8")
    print(alvo, len(cods), "códigos")


if __name__ == "__main__":
    main(*sys.argv[1:])
