-- Extrai as famílias do tema 1_offshore (plano A), depósitos de 2005 a 2015; o alvo do teste não é lido.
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
    AND filing_date BETWEEN 20050101 AND 20151231
),
familias_do_tema AS (
  SELECT DISTINCT p.familia
  FROM pub AS p, UNNEST(p.codigos) AS c
  WHERE c IN (
    'B63B21/50', 'B63B22/02', 'B63B35/03', 'B63B35/44', 'E02B17/00', 'E02B17/02',
    'E02B17/04', 'E02B17/06', 'E02B17/08', 'E21B15/02', 'E21B17/01', 'E21B19/09',
    'E21B25/18', 'E21B29/12', 'E21B33/035', 'E21B33/037', 'E21B33/038', 'E21B33/043',
    'E21B33/064', 'E21B33/076', 'E21B34/04', 'E21B41/04', 'E21B41/06', 'E21B41/08',
    'E21B41/10', 'E21B43/01', 'E21B43/013', 'E21B43/017', 'E21B43/36', 'E21B7/12',
    'E21B7/124', 'E21B7/128', 'E21B7/132', 'E21B7/136', 'F16L1/12', 'F16L1/14',
    'F16L1/15', 'F16L1/16', 'F16L1/18', 'F16L1/19', 'F16L1/20', 'F16L1/225',
    'F16L1/23', 'F16L1/235', 'F16L1/24', 'F16L1/26', 'G01V1/38', 'G01V1/387',
    'G01V1/393'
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
