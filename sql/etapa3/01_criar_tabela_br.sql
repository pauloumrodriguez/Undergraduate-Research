-- Copia as publicações brasileiras (depósitos de 2005 a 2026) para uma tabela pequena, para baratear as consultas seguintes.
CREATE OR REPLACE TABLE ic_br.br_publicacoes AS
SELECT
  publication_number,
  application_number,
  country_code,
  kind_code,
  application_kind,
  family_id,
  publication_date,
  filing_date,
  grant_date,
  priority_date,
  title_localized,
  abstract_localized,
  ARRAY(SELECT AS STRUCT i.code, i.first, i.inventive FROM UNNEST(ipc) AS i) AS ipc,
  ARRAY(SELECT AS STRUCT c.code, c.first, c.inventive FROM UNNEST(cpc) AS c) AS cpc,
  assignee_harmonized,
  inventor_harmonized
FROM `patents-public-data.patents.publications`
WHERE country_code = 'BR'
  AND filing_date BETWEEN 20050101 AND 20261231;
